# INT-72 — Readable machine subtitles, no ASR garbage in football moments, Client hides low-quality subtitles · 2026-12-14

User (after the AI-34 new-video check): "lồng tiếng phụ đề bị nhanh quá so với video và phụ đề AI bị "ÍN RƯN ĐỘN CỨI…" như thế này tóm
tắt không rõ chữ" → chose "Làm cả 2" + "Ẩn đến khi biên tập".

## Diagnosis (video `vid_dnk3n732jq6c`, AI-34 `newvideo_e2e.json`)
- No dubbing/TTS exists; subtitle timestamps are correct overall (0–300 s) but CTC pieces were split at every 200 ms pause and ended on
  their last letter: 98 cues, median 0.96 s, 34 < 0.6 s, subtitles on screen only 136 / 300 s → text flashed by.
- Football key moment quoted "CÀ SỬ THỦA HÀN RẦN": every word is a real syllable, so the per-segment `trusted()` check passed although
  the whole draft scored transcript_quality 0.665.

## Change (code `0aed273`)
- `domain.SubtitleCues` (gateway, machine drafts only): merge pieces < 1 s apart into cues ≤ 80 runes / ≤ 7 s; each cue stays
  ≥ max(1.5 s, runes / 15 cps), never past the next cue − 50 ms, never shorter than its speech. Wired in `orchestrator.doASR`.
- `matchDigest`: segment-text quality < 0.7 → moments from AI clips only, no quote/label from ASR.
- Client `readableSegments()`: transcript_quality < 0.7 → no overlay, transcript empty "Phụ đề đang chờ biên tập." + note; shows again
  once editors fix the subtitles in the CMS (quality ≥ 0.7). CMS unchanged (editors still see the draft). Old videos not reprocessed.

## Verified
- `go vet ./...` + `go test ./...` PASS (new `TestSubtitleCues`, `TestMatchDigestQuotesNothingFromLowQualityTranscript`).
- Client `tsc --noEmit`, lint (1 pre-existing warning), `next build` PASS; fixture e2e (`next start -p 3100`) client_design
  INT-72 + T3.2 + INT-06: 48 passed.
- Deploy (`deploy.txt`): gateway `video-ai-gateway:int72-0aed273` (overlay of int71, `Dockerfile.gateway-overlay`), client
  `video-ai-client:int72-0aed273` (`Dockerfile.client`; built with `-f Dockerfile.int72` because `client/Dockerfile.dockerignore`
  is written for a repo-root context and empties a client-dir context). Both healthy; env hash before = after.
- Live: same 5-min test video re-uploaded (`vid_dnk4ijzwbrqo`, CLAUDE-QA, `live_upload.json`): 64 cues (was 98), median 2.22 s
  (was 0.96), shortest 1.27 s only where the next cue starts, on screen 182 / 300 s (was 136); key moments `Tình huống nổi bật` ×2 with
  empty quotes (`live_analysis.json`). Client as admin (`live-client-1440.png`): no overlay, note "tạm ẩn", transcript "Phụ đề đang chờ
  biên tập.".
- Rollback: pin `video-ai-gateway:int71-ae6c1c8` + `video-ai-client:int70-64c67dc` in `docker-compose.cms-completion.yml`, recreate.

## Follow-up (user upload `vid_dnk50lse7b6v`, news-style football talk, 2026-12-14)
- Subtitles still read as off: the presenter read without a 200 ms pause → one CTC piece 0.8–15.5 s / 220 chars (cue merging never
  splits). Fix `5c544f9`: `ctc_segments(max_chars=80)` cuts at the next space once a piece has 60 chars, with real frame times.
  Inference `ai-v3.4-5c544f9` (`Dockerfile.inference-overlay`, `inference_deploy.txt`: env hash unchanged), healthy, 6 SHA = contract,
  ASR parity 57/57. Same audio through `/v2/asr`: 108 pieces, longest 65 chars / 4.0 s, median 3.02 s (first line 0.8–3.8 s).
  ai-core 342 + inference 65 tests PASS. The stored subtitles of the uploaded video are unchanged (re-upload to see the new cut).
- No highlight: timeline max 15.3 vs clip threshold 51 — a studio news programme has no match action for the highlight model
  (category from vision: Thể thao). No summary: MiniGPT invents facts from this garbled transcript (3 samples: 3 different stories,
  dates not in the video); the number guard dropped it — empty is the intended outcome.

- User upload 2 `vid_dnk65dn4lv0h` (match footage, nhathongtv CC BY `RN7g-ZdZPMU`, 5 min; inference `ai-v3.4-5c544f9`, gateway
  `int72-0aed273`): category Bóng đá (vision), 5 AI clips 21–36 / 81–97 / 188–197 / 227–237 / 257–268 s (scores 63–72, max timeline 81.5,
  threshold 51; frames `user_upload2_clip_frames.jpg`: box attacks + a close-up of players); 59 cues, median 2.67 s, longest 6.1 s / 77
  chars; quality 0.64 → 3 moments "Tình huống nổi bật" without quotes, Client hides subtitles; summary empty until editors confirm labels.

## Not fixed (by design)
The words themselves are still mostly wrong (football CER ≈ 63 %, AI-34); only more training data can improve them.
