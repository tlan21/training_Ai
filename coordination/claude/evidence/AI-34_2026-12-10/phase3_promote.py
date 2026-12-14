"""AI-34 phase 3 promotion helpers (user 2026-12-14 "duyệt hãy cập nhật").

  ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-34_2026-12-10/phase3_promote.py serving
      -> D:/data_training_ai/asr_pseudo_distill_v2_20261211/serving/best.pt: the scored checkpoint 84c2d54a with the two ablation config
         fields added after image ai-v3.3 (block_style='prenorm', pos_encoding='rope' = the old behaviour; pos_encoding is MiniGPT-only)
         removed, because the image's ai_core rejects unknown ModelConfig fields. Asserts every tensor / vocab / metadata is unchanged.
  ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-34_2026-12-10/phase3_promote.py parity
      -> /v2/asr in the running container vs host greedy decode of the ORIGINAL scored checkpoint on the 57 football v3 test clips
         (must be identical) + lexical CER of the container output (must equal phase3_test_report.json). Writes phase3_parity.json.
"""
import hashlib, json, re, sys, unicodedata, zipfile
from pathlib import Path

import torch

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO / 'dist/kaggle/kernel-asr-domain-replay'), str(REPO / 'ai-core')]
sys.stdout.reconfigure(encoding='utf-8')
HERE = Path(__file__).parent
RUN = Path('D:/data_training_ai/asr_pseudo_distill_v2_20261211')
SCORED, SERVING = RUN / 'output/asr_domain_replay_run/asr_ctc/best.pt', RUN / 'serving/best.pt'
SCORED_SHA = '84c2d54a180457e4b92e4aea5d39088f39b26936e32cd0907c42441e01a1fe87'
DROPPED = {'block_style': 'prenorm', 'pos_encoding': 'rope'}
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()  # noqa: E731

if sys.argv[1] == 'serving':
    assert sha(SCORED) == SCORED_SHA
    ckpt = torch.load(SCORED, map_location='cpu', weights_only=False)
    assert {k: ckpt['config'][k] for k in DROPPED} == DROPPED
    serving = {**ckpt, 'config': {k: v for k, v in ckpt['config'].items() if k not in DROPPED}}
    SERVING.parent.mkdir(exist_ok=False)
    torch.save(serving, SERVING)
    back = torch.load(SERVING, map_location='cpu', weights_only=False)
    assert back.keys() == ckpt.keys() and back['state_dict'].keys() == ckpt['state_dict'].keys()
    assert all(torch.equal(back['state_dict'][k], ckpt['state_dict'][k]) for k in ckpt['state_dict'])
    assert all(back[k] == ckpt[k] for k in ckpt if k not in ('state_dict', 'config'))
    assert {**back['config'], **DROPPED} == ckpt['config']
    print('SERVING', SERVING, sha(SERVING), 'tensors', len(ckpt['state_dict']), 'identical')
else:
    import football_intake
    from football_intake import local_transcribe, transcribe
    from lm_tune import score
    P = re.compile(r'[^\w\s]')
    lex = lambda s: ' '.join(P.sub(' ', unicodedata.normalize('NFC', s).upper()).replace('_', ' ').split())  # noqa: E731
    eval_ds = Path('D:/tmp/ai34/eval_ds')
    items = {i['id']: i for i in map(json.loads, (eval_ds / 'eval_items.jsonl').read_text(encoding='utf-8').splitlines()) if i['set'] == 'football'}
    clips = json.loads((HERE / 'football_test_v3.json').read_text(encoding='utf-8'))['clips']
    out = Path('C:/tmp/ai34/p3/parity')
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
    want = json.loads((HERE / 'phase3_test_report.json').read_text(encoding='utf-8'))['football_v3']['candidate']['cer_lex']
    report = {'container': football_intake.CONTAINER, 'scored_checkpoint_sha256': SCORED_SHA, 'serving_checkpoint_sha256': sha(SERVING),
              'identical': sum(same), 'n': len(same), 'container_cer_lex': round(cer_lex, 4), 'scored_cer_lex': want,
              'rows': [{'id': c['id'], 'container': a, 'host_scored_ckpt': b} for c, a, b in zip(clips, container, host)]}
    (HERE / 'phase3_parity.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print('PARITY', sum(same), '/', len(same), 'container CER lex', round(cer_lex, 4), 'scored', want)
    sys.exit(0 if all(same) and abs(cer_lex - want) < 1e-3 else 1)
