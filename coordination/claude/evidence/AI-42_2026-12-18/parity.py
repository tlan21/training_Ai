"""AI-42 promotion parity (only after served_compare.json PASS and the swap): /v2/asr in the running container must return the same
text as the local served path (worker.asr, B = v6 + AI-42 dev setting, served_B_football_texts.json) on the 57 football v3 clips.

  ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-42_2026-12-18/parity.py
"""
import hashlib, json, sys, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO / 'dist/kaggle/kernel-asr-domain-replay'), str(REPO / 'ai-core')]
sys.stdout.reconfigure(encoding='utf-8')
from football_intake import CONTAINER, transcribe  # noqa: E402

HERE, EVAL = Path(__file__).parent, Path('D:/tmp/ai34/eval_ds')
active = REPO / 'ai-core/checkpoints/asr_ctc/best.pt'
assert hashlib.sha256(active.read_bytes()).hexdigest().startswith('4d2c35df'), 'v6 is not the active checkpoint'
decoder = json.loads((active.parent / 'lm_decoder.json').read_text(encoding='utf-8'))
assert decoder['acoustic_checkpoint_sha256'].startswith('4d2c35df')
local = json.loads((HERE / 'served_B_football_texts.json').read_text(encoding='utf-8'))
items = {i['id']: i for i in map(json.loads, (EVAL / 'eval_items.jsonl').read_text(encoding='utf-8').splitlines()) if i['set'] == 'football'}
out = Path('E:/tmp/ai42/parity')
out.mkdir(parents=True, exist_ok=True)
paths = []
with zipfile.ZipFile(EVAL / 'eval_audio.zip') as zf:
    for cid in local:
        p = out / f'{cid}.wav'
        p.write_bytes(zf.read(items[cid]['member']))
        paths.append(p)
container = transcribe(paths)
same = [a.split() == b.split() for a, b in zip(container, local.values())]  # the API strips edge whitespace
report = {'container': CONTAINER, 'active_sha256': hashlib.sha256(active.read_bytes()).hexdigest(), 'lm_decoder': decoder,
          'identical': sum(same), 'n': len(same), 'rows': [{'id': k, 'container': a, 'local_served': b} for k, a, b in zip(local, container, local.values())]}
(HERE / 'parity.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
print('PARITY', sum(same), '/', len(same))
sys.exit(0 if all(same) else 1)
