"""Highlight Fusion VONG 10 — PHA 1 (AI-33): pretrain tren Mr.HiSum (1.000 video, nhan Most Replayed WEAK_PUBLIC).

Dang ky truoc: .claude/evaluation_plan.md §2.1 "Vong 10". Pha 1 chay kernel rieng (khong can nhan nguoi) de pha 2
(`ai-core-fusion-r10`, 18 run) doc best.pt qua kernel_sources. Cong thuc pha 1 = Fusion d128/p0.3, lr 3e-4, wd 0.3, 4000 buoc,
warmup 5%, bf16, batch 32, cua so 120 s stride 60, chuan hoa theo video + augment, seed 1337; best.pt theo F1 val Mr.HiSum (100 video).
SANITY bat buoc (FAIL -> dung): gradient check, AdamW parity, overfit 1 batch Mr.HiSum (4 cua so) < 0.05.
Khong dung bat ky du lieu bong da / tin tuc nguoi, khong test.
Output: pretrain_summary.json, pretrain/highlight_fusion/{best.pt,history.json}.
Chay thu local: R10_CODE=<ai-core> R10_INPUT=<dir co mrhisum_features_1000.pt> R10_OUT=<dir> R10_STEPS=20 R10_ALLOW_CPU=1.
"""

import glob
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile

WIN, D_MODEL, DROPOUT, LR, WD, SEED = 120, 128, 0.3, 3e-4, 0.3, 1337
STEPS = int(os.environ.get('R10_STEPS', 4000))
INPUT, OUT = os.environ.get('R10_INPUT', '/kaggle/input'), os.environ.get('R10_OUT', '/kaggle/working')

# ---------------------------------------------------------------- 0. ai_core (copy -> pytest can run its tests)
CODE = os.environ.get('R10_CODE', '/tmp/code')
if not os.path.isdir(f'{CODE}/ai_core'):
    z = glob.glob(f'{INPUT}/**/ai_core.zip', recursive=True)
    pkg = [os.path.dirname(p) for p in glob.glob(f'{INPUT}/**/ai_core/__init__.py', recursive=True)
           if os.path.isdir(os.path.join(os.path.dirname(p), 'training'))]
    if z:
        with zipfile.ZipFile(z[0]) as f:
            f.extractall(CODE)
    elif pkg:
        shutil.copytree(pkg[0], f'{CODE}/ai_core')
    else:
        raise SystemExit('KHONG thay ai_core (zip hoac thu muc) trong input')
sys.path.insert(0, CODE)

import torch                                                            # noqa: E402
from torch.utils.data import DataLoader                                 # noqa: E402

if not torch.cuda.is_available() and not os.environ.get('R10_ALLOW_CPU'):
    raise SystemExit('Khong co GPU — bat Accelerator GPU T4 roi chay lai')
DEV = 'cuda' if torch.cuda.is_available() else 'cpu'
print('torch', torch.__version__, '|', torch.cuda.get_device_name(0) if DEV == 'cuda' else 'CPU', flush=True)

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
f = glob.glob(f'{INPUT}/**/mrhisum_features_1000.pt', recursive=True)
if len(f) != 1:
    raise SystemExit(f'can dung 1 mrhisum_features_1000.pt, thay {f}')
raw = torch.load(f[0], map_location='cpu', weights_only=False)
if (len(raw['train']), len(raw['val'])) != (900, 100):
    raise SystemExit(f"cho doi train 900 / val 100, thay {len(raw['train'])}/{len(raw['val'])}")
DATA = {s: [{**h, 'vision': normalize_per_video(h['vision']), 'audio': normalize_per_video(h['audio'])} for h in raw[s]]
        for s in ('train', 'val')}
VDIM, ADIM = DATA['train'][0]['vision'].shape[-1], DATA['train'][0]['audio'].shape[-1]
tr = HighlightWindowDataset(DATA['train'], WIN, WIN // 2, augment=True)
va = HighlightWindowDataset(DATA['val'], WIN, WIN // 2)
print(f'DATA OK: windows train {len(tr)} / val {len(va)} | vision {VDIM} audio {ADIM}', flush=True)


def make(seed, dropout):
    set_seed(seed)
    mcfg = ModelConfig(name='highlight_fusion', d_model=D_MODEL, n_heads=8, dropout=dropout,
                       vision_dim=VDIM, audio_dim=ADIM, window_seconds=WIN)
    return build_model('highlight_fusion', mcfg), mcfg


# ---------------------------------------------------------------- 2. sanity
here = os.getcwd()
os.chdir(CODE)
lines = []
for name, target in (('gradient check < 1e-4', 'ai_core/tests/test_gradient_check.py'),
                     ('AdamW parity < 1e-6', 'ai_core/tests/test_adamw_parity.py')):
    r = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', target], capture_output=True, text=True)
    lines.append(f"SANITY {name}: {'PASS' if r.returncode == 0 else 'FAIL'} | {r.stdout.strip().splitlines()[-1]}")
    if r.returncode:
        print(r.stdout[-3000:], r.stderr[-2000:])
os.chdir(here)
ds = HighlightWindowDataset(DATA['train'], WIN, WIN // 2)
g = torch.Generator().manual_seed(0)
batch = [torch.stack(t).to(DEV) for t in zip(*[ds[int(i)] for i in torch.randint(len(ds), (4,), generator=g)])]
model, _ = make(0, 0.0)
model.to(DEV).train()
opt = AdamW(split_decay_params(model), lr=1e-3, weight_decay=0.0)
for step in range(300):
    for grp in opt.param_groups:
        grp['lr'] = 1e-3 * min(1.0, (step + 1) / 100)
    opt.zero_grad()
    loss = LOSS_FNS['highlight_fusion'](model, batch)
    loss.backward()
    opt.step()
lines.append(f"SANITY overfit 1 batch Mr.HiSum (4 x {WIN} s, 300 buoc): {'PASS' if loss.item() < 0.05 else 'FAIL'} | loss {loss.item():.4f}")
del model, opt
print('\n'.join(lines), flush=True)
if any('FAIL' in s for s in lines):
    raise SystemExit('Sanity FAIL — khong train')

# ---------------------------------------------------------------- 3. pretrain
t0, ckpt_dir = time.time(), f'{OUT}/pretrain'
model, mcfg = make(SEED, DROPOUT)
tcfg = TrainConfig(model='highlight_fusion', lr=LR, weight_decay=WD, batch_size=32, max_steps=STEPS, warmup_ratio=0.05,
                   precision='bf16', seed=SEED, eval_every=min(100, STEPS), metric_name='f1', ckpt_dir=ckpt_dir, log_dir='',
                   val_loss=True)
Trainer(model, DataLoader(tr, batch_size=32, shuffle=True, drop_last=True, num_workers=2, pin_memory=DEV == 'cuda'),
        DataLoader(va, batch_size=32), tcfg, loss_fn=LOSS_FNS['highlight_fusion'], model_cfg=mcfg,
        compute_metric=_highlight_metric).train()
m = load_checkpoint(ckpt_dir + '/highlight_fusion/best.pt')['metrics']
summary = {'registered': '.claude/evaluation_plan.md §2.1 Vong 10 (pha 1)', 'sanity': lines,
           'recipe': {'d_model': D_MODEL, 'dropout': DROPOUT, 'steps': STEPS, 'lr': LR, 'wd': WD, 'window': WIN, 'seed': SEED},
           'windows': {'train': len(tr), 'val': len(va)}, 'best': {'val_f1_mrhisum': m['f1'], 'step': m['step']},
           'minutes': round((time.time() - t0) / 60, 1)}
json.dump(summary, open(f'{OUT}/pretrain_summary.json', 'w'), indent=1)
print(json.dumps(summary, indent=1))
print('PHA 1 XONG. Tai pretrain/highlight_fusion/best.pt; pha 2 doc qua kernel_sources.')
