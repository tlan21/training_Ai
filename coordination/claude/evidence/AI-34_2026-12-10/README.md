# AI-34 — ASR distillation from teacher models · phase 1: zero-shot teachers on the human-transcribed tests · 2026-12-10

User 2026-12-10: "đồng ý dùng mô hình khác train cho model của tôi" → pseudo-labels allowed for ASR only, conditions in `.claude/CLAUDE.md`.
Teachers: `openai/whisper-large-v3` (apache-2.0, faster-whisper "large-v3") and `vinai/PhoWhisper-large` (bsd-3-clause, converted to
CTranslate2 float16). Decode: vi, transcribe, beam 5, default temperature fallback, **no VAD**, no previous-text conditioning.

## Setup
- Tests (same items/refs as AI-27/AI-30): football v2 59 clips (9 held-out channels), VIVOS test 760, FLEURS test 857 (4.08 h).
  `build_eval_dataset.py` → private Kaggle dataset `traininghighlight/asr-teacher-eval-v1` (test audio only; never trained on).
- Kernel `dist/kaggle/kernel-asr-teacher-zero-shot` = `traininghighlight/asr-teacher-zero-shot-v1` v3 (v1: Kaggle PyAV lacks
  `metadata_errors` → decode with soundfile; v2: image without CUDA-12 cuBLAS/cuDNN 9 → pip + re-exec with LD_LIBRARY_PATH).
- `score_teachers.py`: registered scorer (`lm_tune.score`, punctuation kept — reproduces AI-30 active 74.62 % / 103.29 % exactly) and a
  punctuation-free "lexical" scorer applied to every system; paired bootstrap CI95 vs active `7c497d43`. Outputs `teacher_eval_report.json`,
  hypotheses in `kaggle_v3/`.

## Results (VERIFIED-NOW) — CER / WER, lexical scorer (registered in the report)
| set | active asr_ctc 7c497d43 | Whisper large-v3 | PhoWhisper-large | teacher agreement (CER < 15 %) |
|---|---|---|---|---|
| football (59) | 74.5 / 103.1 | 74.8 / 89.1 (ΔCER +0.3 [−11.3, +11.9]) | 85.7 / 96.3 (ΔCER +11.2 [−9.1, +33.6]) | 22 % of clips |
| VIVOS test (760) | 13.0 / 34.9 | 10.2 / 15.5 | **2.4 / 5.3** (likely in PhoWhisper's training data — not a fair number) | 90 % |
| FLEURS test (857) | 33.9 / 69.7 | **4.3 / 8.8** (ΔCER −29.6 [−30.5, −28.7]) | 5.9 / 9.0 (ΔCER −28.0 [−28.8, −27.2]) | 88 % |
Runtime on Kaggle T4: real-time factor 0.12 (large-v3) / 0.13 (PhoWhisper); GPU memory ≈ 3.7–3.9 GB float16.

## Why football looks as bad as the active model (diagnosis, not a gate decision)
- **Whisper large-v3 hallucinates on 38/59 football clips** ("HÃY SUBSCRIBE CHO KÊNH … ĐỂ KHÔNG BỎ LỠ NHỮNG VIDEO HẤP DẪN"; 2/760 VIVOS,
  3/857 FLEURS). On the 21 clips without it: active 68.1 % (median 67.0 %), Whisper 45.1 % (median 33.1 %), PhoWhisper 48.6 % (median 34.1 %).
- **PhoWhisper does not hallucinate (1/59) but outputs ~1.32× the reference length (median); 30/59 clips > 1.3×, none < 0.7×.**
  Spot checks show coherent extra speech beyond the reference (e.g. fb_4VpmnSBcwD8_00496) → many football references look **incomplete
  for their 20 s clip**, which inflates every system's CER (the active model scored against the same refs). Needs a human listen to confirm.
- 26/59 football refs write numbers as digits ("20", "1 1", "86"); PhoWhisper writes words ("HAI MƯƠI") → counted as errors.

## Phase-1 conclusion
Teachers are far better than the active model on clean speech (FLEURS ~30 pt CER lower). On football the registered numbers do not clear the
planned "≲ 20–30 % CER" bar, but they are confounded by Whisper hallucination and by reference coverage/number formatting. PhoWhisper is the
usable football teacher; Whisper large-v3 needs VAD / hallucination filtering before it can serve as the second teacher.

## Kernel v4 — Whisper large-v3 + Silero VAD + hallucination_silence_threshold 2 s (`kaggle_v4/`, report now has 4 systems)
| set | Whisper v3 (no VAD) | Whisper + VAD | hallucinated clips (no VAD → VAD) |
|---|---|---|---|
| football (59) | 74.8 / 89.1 | 71.7 / 85.9 (ΔCER vs active −2.7 [−15.1, +9.8]) | 38 → **25** |
| VIVOS test | 10.2 / 15.5 | 8.8 / 14.7 | 2 → 1 |
| FLEURS test | 4.3 / 8.8 | 4.3 / 9.0 | 3 → 1 |
VAD removes only a third of the football hallucinations → Whisper large-v3 is not usable as a football teacher as is; PhoWhisper-large
(1/59) stays the primary teacher. RTF 0.134, GPU ≈ 3.7–3.9 GB.

## Football test references (human check, `ref_check_received_khoatm.json`)
12 clips, check-only page (`build_ref_check_page.py`, shuffled, ratio hidden): 3/3 controls complete; 5/9 suspects (PhoWhisper 2.8–4.9×
longer) **missing the end**; the other 4 complete — there PhoWhisper's extra text is wrong. One answer ("complete") carries a note saying the
reference is missing words → re-asked. Completion page (`build_ref_completion_page.py`, 27 clips = 5 confirmed + 1 contradictory + 21
unchecked with ratio > 1.3, no machine text shown) sent to the user → football test v3, then re-score every system.

## Football test v3 (human completions, `football_test_v3.py` → `football_test_v3.json`, `football_v3_report.json`)
User completion export `ref_completion_received.json` (khoatm, machine_text_shown=false, 27 clips): 12 complete, 12 end + 1 start added,
2 "middle" additions without a position → excluded (57 clips). Interpretations recorded per clip (typed text wins over the radio choice;
a start field reading "thiếu phần cuối" is a note). CER / WER, punctuation-free (registered scorer in the report):
| system | CER | WER | median CER | ΔCER vs active (CI95) |
|---|---|---|---|---|
| active asr_ctc 7c497d43 | 71.8 | 98.8 | 73.0 | — |
| PhoWhisper-large | 61.4 | 71.4 | 43.0 | −10.3 [−24.4, +5.1] |
| Whisper large-v3 | 67.8 | 81.9 | 77.1 | −4.0 [−13.2, +5.6] |
| Whisper large-v3 + VAD | 61.8 | 75.3 | 69.9 | −10.0 [−19.2, −0.1] |
PhoWhisper is channel-dependent (median CER: broadcast-like channels 17–33 %, amateur InternShip 71 % / Lê Hiển 68 %) and also loops
("BỐN BỐN …") or appends channel outros. **Filter calibration on human refs** (PhoWhisper labels kept if max compression_ratio ≤ 2.4, min
avg_logprob ≥ −1, max no_speech_prob ≤ 0.6, 3–25 chars/s, no outro/subscribe text in either teacher, PhoWhisper vs Whisper-VAD CER < 0.15):
football keeps 14/57 clips at mean CER 29.8 % (median 20.1 %) vs 61.4 % unfiltered; FLEURS keeps 752/857 at 3.1 %. Small sample (14) —
indicative only. Candidate pool for phase 2: `football_asr_sources/candidates.json` 366 CC BY videos (94 h); minus the 9 test channels
→ 347 videos / 87.7 h / 133 channels.
