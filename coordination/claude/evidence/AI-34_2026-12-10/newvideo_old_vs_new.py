"""AI-34: old (7c497d43) vs new (84c2d54a = served a0e54b66) ASR on the brand-new 5-min video (no human reference) — same 15 × 20 s
windows, same greedy decode as the service, scored with the gateway's transcript_quality rule (backend/internal/domain/transcript.go:
share of words that are VIVOS syllables or numbers).

  ai-core/.venv/Scripts/python.exe coordination/claude/evidence/AI-34_2026-12-10/newvideo_old_vs_new.py <dir of w*.wav> <out.json>
"""
import json, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO / 'dist/kaggle/kernel-asr-domain-replay'), str(REPO / 'ai-core')]
from football_intake import local_transcribe  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')
SYL = set((REPO / 'backend/internal/domain/vi_syllables.txt').read_text(encoding='utf-8').split())


def quality(text):
    words = [w.strip(''.join(c for c in w if not (c.isalpha() or c.isdigit()))) for w in text.lower().split()]
    words = [w for w in words if w]
    return sum(w in SYL or not any(c.isalpha() for c in w) for w in words) / max(1, len(words)), len(words)


paths = sorted(Path(sys.argv[1]).glob('w*.wav'))
models = {'old_7c497d43': REPO / 'ai-core/checkpoints/_archive/asr_ctc_7c497d43/best.pt',
          'new_84c2d54a': Path('D:/data_training_ai/asr_pseudo_distill_v2_20261211/output/asr_domain_replay_run/asr_ctc/best.pt')}
report = {}
for name, ckpt in models.items():
    texts = [' '.join(t.split()) for t in local_transcribe(ckpt, paths)]
    q, n = quality(' '.join(texts))
    report[name] = {'transcript_quality': round(q, 3), 'words': n, 'texts': texts}
    print(name, 'quality', round(q, 3), 'words', n, flush=True)
Path(sys.argv[2]).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
for i in (0, 4, 8, 12):
    print(f'--- window {i} ({i * 20}-{i * 20 + 20} s)')
    for name in models:
        print(name[:3].upper(), report[name]['texts'][i][:160])
