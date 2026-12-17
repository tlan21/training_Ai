import io, json, re, sys, unicodedata, zipfile
from pathlib import Path
import numpy as np
REPO = Path('E:/traning_ai')
sys.path[:0] = [str(REPO / 'dist/kaggle/kernel-asr-domain-replay'), str(REPO / 'ai-core')]
from lm_tune import acoustic, score
P = re.compile(r'[^\w\s]')
lex = lambda s: ' '.join(P.sub(' ', unicodedata.normalize('NFC', s).upper()).replace('_', ' ').split())
EVAL = Path('D:/tmp/ai34/eval_ds')
v3 = {c['id']: c['ref'] for c in json.loads((REPO / 'coordination/claude/evidence/AI-34_2026-12-10/football_test_v3.json').read_text(encoding='utf-8'))['clips']}
items = [json.loads(l) for l in (EVAL / 'eval_items.jsonl').read_text(encoding='utf-8').splitlines()]
its = [i for i in items if i['set'] == 'football' and i['id'] in v3]
zf = zipfile.ZipFile(EVAL / 'eval_audio.zip')
out = {}
for role, ck in (('active', REPO / 'ai-core/checkpoints/asr_ctc/best.pt'), ('v4', Path(sys.argv[1]))):
    rows_of, _ = acoustic(ck)
    hyps = [lex(rows_of(io.BytesIO(zf.read(i['member'])))[1]) for i in its]
    out[role] = (hyps, np.array(score([{'ref': lex(v3[i['id']])} for i in its], hyps)[2]))
d = out['v4'][1] - out['active'][1]
print('mean delta', d.mean(), 'median', np.median(d), 'better', (d < 0).sum(), 'worse', (d > 0).sum())
for k in np.argsort(-d)[:6]:
    print(its[k]['id'], 'act %.2f v4 %.2f' % (out['active'][1][k], out['v4'][1][k]), 'reflen', len(lex(v3[its[k]['id']])), 'hyplen act', len(out['active'][0][k]), 'v4', len(out['v4'][0][k]))
    print('  V4:', out['v4'][0][k][:200])
print('mean without top3 worst', np.delete(d, np.argsort(-d)[:3]).mean())
