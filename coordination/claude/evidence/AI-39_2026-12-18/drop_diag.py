"""AI-39 non-gating diagnostic (TASKS §AI-39): characters emitted by active vs candidate on the AI-38 clips the rater marked "Bỏ"
(drop = unintelligible). More characters on such clips = garbage-insertion risk (AI-37 failure mode). Greedy, same decoder as gate_score.

  PYTHONUTF8=1 ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-39_2026-12-18/drop_diag.py <candidate best.pt>
"""
import hashlib, io, json, re, sys, unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO / 'dist/kaggle/kernel-asr-domain-replay'), str(REPO / 'ai-core')]
from lm_tune import acoustic  # noqa: E402

AI38 = REPO / 'coordination/claude/evidence/AI-38_2026-12-17'
P = re.compile(r'[^\w\s]')
lex = lambda s: ' '.join(P.sub(' ', unicodedata.normalize('NFC', s).upper()).replace('_', ' ').split())  # noqa: E731
export = json.loads((AI38 / 'football_v4_received_thanhlan.json').read_text(encoding='utf-8'))
sel = {c['id']: c for c in json.loads((AI38 / 'football_v4_selection.json').read_text(encoding='utf-8'))['clips']}
drop = [a['id'] for a in export['answers'] if a['answer'] == 'drop']
audio = {}
for i in drop:
    b = (Path('E:/tmp/ai38/clips') / f'{i}.wav').read_bytes()
    assert hashlib.sha256(b).hexdigest() == sel[i]['wav_sha256'], i
    audio[i] = b
out = {}
for role, ck in (('active', REPO / 'ai-core/checkpoints/asr_ctc/best.pt'), ('candidate', Path(sys.argv[1]))):
    rows_of, _ = acoustic(ck)
    out[role] = {i: lex(rows_of(io.BytesIO(audio[i]))[1]) for i in drop}
chars = {r: sum(len(h.replace(' ', '')) for h in out[r].values()) for r in out}
report = {'clips': len(drop), 'non_space_chars': chars,
          'clips_more_chars_candidate': sum(len(out['candidate'][i]) > len(out['active'][i]) for i in drop),
          'clips_fewer_chars_candidate': sum(len(out['candidate'][i]) < len(out['active'][i]) for i in drop),
          'per_clip': {i: {'active': out['active'][i], 'candidate': out['candidate'][i]} for i in drop}}
(Path(__file__).parent / 'drop_diag.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps({k: v for k, v in report.items() if k != 'per_clip'}, ensure_ascii=False))
