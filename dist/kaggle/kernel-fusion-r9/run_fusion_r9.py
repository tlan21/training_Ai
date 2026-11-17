"""Highlight Fusion VONG 9 (AI-32): bong da + tin tuc nhieu kenh (v1 10 video + v2 30 video, nhan nguoi).

Dang ky truoc: .claude/evaluation_plan.md §2.1 "Vong 9". Kernel MOI traininghighlight/ai-core-fusion-r9 (output r8 phai con).
Cong thuc = vong 8 (chuan hoa theo video + augment, d128/p0.3, lr 3e-4, wd 0.3, 4000 buoc, warmup 5%, bf16, batch 32,
cua so 120 s stride 60, best.pt theo val F1 gop bong da + tin tuc, val_loss ghi history).
Bien the: lap video tin tuc TRAIN x1, x3, x10; seed 1337/1338/1339 -> 9 run.
Val tin tuc = 8 video co dinh trong split_r9.json (v1 val 3 + v2 val 5), da chia TRUOC khi co nhan.
SANITY bat buoc (FAIL -> dung): gradient check, AdamW parity, overfit 1 batch that (2 cua so bong da + 2 tin tuc) < 0.05.
TAP TEST KHONG XUAT HIEN O DAY. Chon bien the (P2: tau theo the loai, chi val) va test 1 lan lam LOCAL.
Output: r9_summary.json, r9_rep{r}_s{seed}/highlight_fusion/{best.pt,history.json}. TAI VE truoc khi push version khac.
"""

import glob
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile

REPS, SEEDS = (1, 3, 10), (1337, 1338, 1339)
WIN, D_MODEL, DROPOUT, STEPS, LR, WD = 120, 128, 0.3, 4000, 3e-4, 0.3
OUT = '/kaggle/working'

# ---------------------------------------------------------------- 0. ai_core (copy -> pytest can run its tests)
CODE = '/tmp/code'
if not os.path.isdir(f'{CODE}/ai_core'):
    z = glob.glob('/kaggle/input/**/ai_core.zip', recursive=True)
    pkg = [os.path.dirname(p) for p in glob.glob('/kaggle/input/**/ai_core/__init__.py', recursive=True)
           if os.path.isdir(os.path.join(os.path.dirname(p), 'training'))]
    if z:
        with zipfile.ZipFile(z[0]) as f:
            f.extractall(CODE)
    elif pkg:
        shutil.copytree(pkg[0], f'{CODE}/ai_core')
    else:
        raise SystemExit('KHONG thay ai_core (zip hoac thu muc) trong /kaggle/input')
sys.path.insert(0, CODE)

import torch                                                            # noqa: E402
from torch.utils.data import DataLoader                                 # noqa: E402

if not torch.cuda.is_available():
    raise SystemExit('Khong co GPU — bat Accelerator GPU T4 roi chay lai')
print('torch', torch.__version__, '|', torch.cuda.get_device_name(0), flush=True)

from ai_core import build_model                                         # noqa: E402
from ai_core.config import ModelConfig, TrainConfig                     # noqa: E402
from ai_core.optim import AdamW, split_decay_params                     # noqa: E402
from ai_core.scripts.train import _highlight_metric                     # noqa: E402
from ai_core.training import Trainer                                    # noqa: E402
from ai_core.training.checkpoint import load_checkpoint                 # noqa: E402
from ai_core.training.datasets import HighlightWindowDataset            # noqa: E402
from ai_core.training.datasets.highlight_dataset import normalize_per_video  # noqa: E402
from ai_core.training.loss_fns import LOSS_FNS                          # noqa: E402
from ai_core.training.trainer import set_seed                           # noqa: E402


# ---------------------------------------------------------------- 1. data
def one(pattern):
    f = glob.glob(f'/kaggle/input/**/{pattern}', recursive=True)
    if len(f) != 1:
        raise SystemExit(f'can dung 1 file {pattern}, thay {f}')
    return f[0]


def normed(halves):
    return [{**s, 'vision': normalize_per_video(s['vision']), 'audio': normalize_per_video(s['audio'])} for s in halves]


raw = torch.load(one('highlight_features_140.pt'), map_location='cpu', weights_only=False)
if sum(len(v) for v in raw.values()) != 273:
    raise SystemExit('Cho doi 273 hiep — sai dataset')
VDIM, ADIM = raw['train'][0]['vision'].shape[-1], raw['train'][0]['audio'].shape[-1]
SOCCER = {s: normed(raw[s]) for s in ('train', 'val')}
del raw                                                                 # test never used here
v1 = torch.load(one('highlight_news_labeled.pt'), map_location='cpu', weights_only=False)
v2 = torch.load(one('highlight_news_v2_labeled.pt'), map_location='cpu', weights_only=False)
split = json.load(open(one('split_r9.json'), encoding='utf-8'))
news = {s: v1[s] + v2[s] for s in ('train', 'val')}
names = {s: [h['name'] for h in news[s]] for s in news}
print('news', {s: len(n) for s, n in names.items()}, names['val'], flush=True)
if len(v1['train']) != 7 or len(v1['val']) != 3:
    raise SystemExit('Cho doi tin tuc v1 train 7 / val 3 video')
if not set(names['val']) <= set(split['val']) or not set(names['train']) <= set(split['train']) or not news['train'] \
        or len(set(names['train'] + names['val'])) != len(names['train']) + len(names['val']):
    raise SystemExit('split tin tuc khong khop split_r9.json / trung video')
NEWS = {s: normed(h) for s, h in news.items()}


def make(seed, dropout):
    set_seed(seed)
    mcfg = ModelConfig(name='highlight_fusion', d_model=D_MODEL, n_heads=8, dropout=dropout,
                       vision_dim=VDIM, audio_dim=ADIM, window_seconds=WIN)
    return build_model('highlight_fusion', mcfg), mcfg


# ---------------------------------------------------------------- 2. sanity
os.chdir(CODE)
lines = []
for name, target in (('gradient check < 1e-4', 'ai_core/tests/test_gradient_check.py'),
                     ('AdamW parity < 1e-6', 'ai_core/tests/test_adamw_parity.py')):
    r = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', target], capture_output=True, text=True)
    lines.append(f"SANITY {name}: {'PASS' if r.returncode == 0 else 'FAIL'} | {r.stdout.strip().splitlines()[-1]}")
    if r.returncode:
        print(r.stdout[-3000:], r.stderr[-2000:])
g = torch.Generator().manual_seed(0)
picks = []
for halves in (SOCCER['train'], NEWS['train']):
    ds = HighlightWindowDataset(halves, WIN, WIN // 2)
    picks += [ds[int(i)] for i in torch.randint(len(ds), (2,), generator=g)]
batch = [torch.stack(t).cuda() for t in zip(*picks)]
model, _ = make(0, 0.0)
model.cuda().train()
opt = AdamW(split_decay_params(model), lr=1e-3, weight_decay=0.0)
for step in range(300):
    for grp in opt.param_groups:
        grp['lr'] = 1e-3 * min(1.0, (step + 1) / 100)
    opt.zero_grad()
    loss = LOSS_FNS['highlight_fusion'](model, batch)
    loss.backward()
    opt.step()
lines.append(f"SANITY overfit 1 batch that (2 bong da + 2 tin tuc x {WIN} s, 300 buoc): "
             f"{'PASS' if loss.item() < 0.05 else 'FAIL'} | loss {loss.item():.4f}")
del model, opt
torch.cuda.empty_cache()
print('\n'.join(lines), flush=True)
if any('FAIL' in s for s in lines):
    raise SystemExit('Sanity FAIL — khong train')

# ---------------------------------------------------------------- 3. train 9 runs
va = HighlightWindowDataset(SOCCER['val'] + NEWS['val'], WIN, WIN // 2)
summary = {'registered': '.claude/evaluation_plan.md §2.1 Vong 9', 'sanity': lines, 'news_split': names,
           'recipe': {'d_model': D_MODEL, 'dropout': DROPOUT, 'steps': STEPS, 'lr': LR, 'wd': WD, 'window': WIN}, 'variants': {}}
for rep in REPS:
    tr = HighlightWindowDataset(SOCCER['train'] + NEWS['train'] * rep, WIN, WIN // 2, augment=True)
    for seed in SEEDS:
        t0, name = time.time(), f'rep{rep}_s{seed}'
        ckpt_dir = f'{OUT}/r9_{name}'
        model, mcfg = make(seed, DROPOUT)
        tcfg = TrainConfig(model='highlight_fusion', lr=LR, weight_decay=WD, batch_size=32, max_steps=STEPS,
                           warmup_ratio=0.05, precision='bf16', seed=seed, eval_every=100, metric_name='f1',
                           ckpt_dir=ckpt_dir, log_dir='', val_loss=True)
        Trainer(model, DataLoader(tr, batch_size=32, shuffle=True, drop_last=True, num_workers=2, pin_memory=True),
                DataLoader(va, batch_size=32), tcfg, loss_fn=LOSS_FNS['highlight_fusion'], model_cfg=mcfg,
                compute_metric=_highlight_metric).train()
        m = load_checkpoint(ckpt_dir + '/highlight_fusion/best.pt')['metrics']
        summary['variants'][name] = {'val_f1_combined': m['f1'], 'step': m['step'], 'train_windows': len(tr)}
        print(f"{name}: combined val F1 {m['f1']:.4f} @ step {m['step']} | train windows {len(tr)} "
              f"({(time.time() - t0) / 60:.1f} phut)", flush=True)
        json.dump(summary, open(f'{OUT}/r9_summary.json', 'w'), indent=1)
print(json.dumps(summary, indent=1))
print('CHUA CHAM TEST. Chon bien the (P2) + quyet dinh local theo evaluation_plan §2.1 Vong 9.')
