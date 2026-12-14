# AI-35 — real-world human ASR test (realworld_v1) + LM decoding for a0e54b66 · 2026-12-14

## A — realworld_v1 (test only, never trained on)
- 13 CC BY YouTube videos, 13 channels never used in any ASR data, 6 genres (`realworld_candidates.py`, `realworld_fetch.py`,
  `realworld_v1_selection.json`); 4 × 20 s per video at 20/40/60/80 % of its length, fixed before listening or decoding.
- Transcription page `build_realworld_page.py` (blank boxes, no machine text). Export `realworld_v1_received_lannt.json`:
  47 done / 5 dropped (cooking video JcP8Q5GMydM ×4, a-E6vERqUtY_2). Frozen `realworld_v1_test.json` sha256 `92e5b3b2…` before scoring.
- Provenance note: the export carries `machine_text_shown: true` although the page hard-codes `false` (exported from a modified copy
  of the page). User attested 2026-12-14 "tự nghe" (a person listened and typed). Recorded as unexplained; refs contain a few apparent
  typos ("chất mà túy", "dây trò", "tính nhiệm") that penalise correct hypotheses (e.g. LM output "TÍN NHIỆM").

## B — decoder re-tune (dev only) → `lm_dev.py`, `lm_dev_report.json`, `lm_dev.log`
- LM unchanged (AI-26, `D:/data_training_ai/asr_lm_v1/lm.json` sha256 `f521a3cd…`). Dev = 28 football val (completed refs) + 10 news val.
- 80 settings; rule "lowest CER_lex with WER_lex ≤ greedy" → α 0.5 · β 3 · partial −1 · oov −5: dev CER 57.4 → 53.6 %, WER 101.1 → 82.9 %.
  The chosen point is on the grid edge (largest α and β); grid kept as registered.

## Gate (registered 2026-12-14, `25700b4`) — scored once, `lm_score.py` → `lm_test_report.json`, `lm_score.log`

| test | greedy CER / WER | beam+LM CER / WER | ΔCER CI95 | decode s/clip mean · max |
|---|---|---|---|---|
| realworld_v1 (47) | 56.08 / 96.75 | 54.41 / 84.02 | [−2.76, −0.52] | 1.55 · **3.81** |
| football v3 (57) | 63.35 / 100.92 | 61.15 / 89.27 | [−3.36, −1.10] | 1.26 · 3.80 |
| VIVOS test (760) | 12.87 / 34.61 | 10.04 / 22.12 | [−3.15, −2.48] | 0.06 · 0.25 |
| FLEURS test (857) | 27.45 / 60.17 | 24.59 / 45.60 | [−3.12, −2.61] | 0.40 · 2.08 |

1 realworld PASS · 2 football PASS · 3 VIVOS/FLEURS PASS · **4 speed ≤ 2 s per 20 s clip FAIL (max 3.81 s)** → **gate FAIL, not deployed.**
Caveat: 194/760 VIVOS test sentences also occur in VIVOS train, whose transcripts are in the LM — the VIVOS gain is inflated
(criterion 3 only requires "not worse", so the decision is unaffected).

realworld_v1 greedy CER by genre (the "real quality" baseline for later ASR candidates): news 37.3 %, talk 41.8 %, review/screen 47.7 %,
vlog 50.7 %, game/live commentary 83.7 %, sermon/lecture 85.5 %.

Deployment, if ever approved, would also need: subtitle timings from the beam path (today `ctc_segments` uses the greedy path) and a
confidence-based `transcript_quality` (the lexicon makes the valid-syllable share ≈ 1).
