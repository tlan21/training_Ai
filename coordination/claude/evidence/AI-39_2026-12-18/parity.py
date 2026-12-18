"""AI-39 promotion parity (user 2026-12-18 "đồng ý thay model đang chạy"), same check as AI-34 phase3_promote.py parity:
/v2/asr in the running container vs host greedy decode of the scored v5 checkpoint on the 57 football v3 test clips (must be identical up to
edge whitespace) + lexical CER of the container output (must equal gate_report.json football_v3 candidate). Writes parity.json.

  ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-39_2026-12-18/parity.py
"""
import hashlib, json, re, sys, unicodedata, zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO / 'dist/kaggle/kernel-asr-domain-replay'), str(REPO / 'ai-core')]
sys.stdout.reconfigure(encoding='utf-8')
import football_intake  # noqa: E402
from football_intake import local_transcribe, transcribe  # noqa: E402
from lm_tune import score  # noqa: E402

HERE = Path(__file__).parent
SCORED = Path('D:/data_training_ai/asr_pseudo_distill_v5_20261218/candidate/best.pt')
SCORED_SHA = 'c74f7edef4636f20d9d41725cdb84c5a618211eb12318a0c8d294f5f8864c98b'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()  # noqa: E731
assert sha(SCORED) == SCORED_SHA == sha(REPO / 'ai-core/checkpoints/asr_ctc/best.pt')
P = re.compile(r'[^\w\s]')
lex = lambda s: ' '.join(P.sub(' ', unicodedata.normalize('NFC', s).upper()).replace('_', ' ').split())  # noqa: E731
eval_ds = Path('D:/tmp/ai34/eval_ds')
items = {i['id']: i for i in map(json.loads, (eval_ds / 'eval_items.jsonl').read_text(encoding='utf-8').splitlines()) if i['set'] == 'football'}
clips = json.loads((HERE.parent / 'AI-34_2026-12-10/football_test_v3.json').read_text(encoding='utf-8'))['clips']
out = Path('E:/tmp/ai39/parity')
out.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(eval_ds / 'eval_audio.zip') as zf:
    paths = []
    for c in clips:
        p = out / (c['id'] + '.wav')
        p.write_bytes(zf.read(items[c['id']]['member']))
        paths.append(p)
container, host = transcribe(paths), local_transcribe(SCORED, paths)
same = [a.split() == b.split() for a, b in zip(container, host)]  # the API strips edge whitespace of the raw greedy decode
cer_lex = score([{'ref': lex(c['ref'])} for c in clips], [lex(h) for h in container])[0]
want = json.loads((HERE / 'gate_report.json').read_text(encoding='utf-8'))['football_v3']['candidate']['cer_lex']
report = {'container': football_intake.CONTAINER, 'scored_checkpoint_sha256': SCORED_SHA, 'identical': sum(same), 'n': len(same),
          'container_cer_lex': round(cer_lex, 4), 'scored_cer_lex': want,
          'rows': [{'id': c['id'], 'container': a, 'host_scored_ckpt': b} for c, a, b in zip(clips, container, host)]}
(HERE / 'parity.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
print('PARITY', sum(same), '/', len(same), 'container CER lex', round(cer_lex, 4), 'scored', want)
sys.exit(0 if all(same) and abs(cer_lex - want) < 1e-3 else 1)
