# INT-73 — quote TL;DR for football without highlight clips + stray-letter ASR lines dropped (2026-12-21)

User (after testing ASR v6, AI-42): "phần Tóm tắt AI (TL;DR) cũng chưa tạo được" → chose "Trích câu từ phụ đề (Recommended)";
English-commentary highlight gave lines "N", "T", "Đ" at 92–99 %: "đa phần tiếng anh sẽ bị như thế này".

## Diagnosis (VERIFIED-NOW)
- `vid_dnq8w1zbldiw` (VIETNAM-JORDAN.mp4, pre-match analysis, 357 s, transcript_quality 0.855): category Bóng đá → genre `match` →
  summary "" until an editor confirms moment labels; highlight model gave 0 clips → 0 moments → never a summary.
- MiniGPT on the same transcript (3 samples, `/v1/completions`, 256 tokens, T 0.7): "Việt Nam gặp Thái Lan ở vòng loại U23 châu Á 2018",
  "Nguyễn Văn Hậu … VFF Cup 2010", "hòa 2-2 … với Nigeria" — all invented → MiniGPT not used.
- `vid_dnq956dfubda` (highlight, English commentary): 14 lines of 1.5 s, text "N", "Đ", "Y C", "N A", "I", "T", confidence 0.92–0.99
  (confidence averages all frames, blanks included). Vietnamese-only ASR picks single letters on foreign speech / crowd.

## Change (5979cff, 5a030dc)
- `domain.SpokenSegments`: also drops lines whose every word is ≤ 1 letter/digit (`strayLetters`). New machine subtitles only;
  old videos are not reprocessed (the noisy video needs a re-upload to show the effect).
- `domain.BuildDigest` genre match with no highlight clip → `quoteSummary`: transcript must be `Summarizable` (≥ 20 words, quality ≥ 0.7
  on drafts); up to 4 `trusted` lines (confidence ≥ 0.6, line quality ≥ 0.7) with ≥ 8 words, one per quarter of the speech, most real
  syllables first then longest (5979cff picked longest only → garbled lines live; fixed in 5a030dc), video order, "Trích phụ đề:\n• …".
  No moments. `summary_matches_moments` = null for such a draft (no "đã sửa tay" warning). OpenAPI unchanged (0.18.2).
- Tests: `TestMatchDigestQuotesWithoutClips`, `TestTranscriptGuards` (stray letters); `go vet ./... && go test ./...` PASS.

## Deploy
- Gateway overlay `video-ai-gateway:int73-5a030dc` (`Dockerfile.gateway-overlay`, base `ai41-80c71eb`), pinned in
  `docker-compose.cms-completion.yml`; recreated with `up -d --no-deps --no-build gateway`; healthy; sorted env hash 2053b9e823a1de7a
  before = after. Rollback: pin `ai41-80c71eb`.

## Live check (admin@local, CMS API)
`POST /api/cms/videos/vid_dnq8w1zbldiw/summary/regenerate` →
```
Trích phụ đề:
• ĐÁNH GIÁ VỀ TỪ QUAN LỰC LƯỢNG TRƯỚC TRẬN ĐẤU GIỮA VIỆT NAM VÀ DO BAN
• TRẬN ĐẤU ĐẦU TIÊN CỦA GOT ĐANG GẶP VIỆT NAM LÀ VÀNG NÀY MƯỜI BA DÂN SÁU LÀ.
• THẮNG NÀO CÒN VIỆT NAM ĐÃ ĐỂ THỦ LƯỚI TÊN NĂM BẠN
• ÔM CÓ QUAN HẢI TIẾN LINH CÔNG PHƯỢNG
```
analysis: summary_status draft, digest_genre match, summary_matches_moments null, 0 key moments.

## Limits
Quotes carry ASR errors (names: "DO BAN"/"GOT ĐANG" = Jordan → AI-43) and may start/end mid-sentence (subtitle lines split on pauses).
Draft only; an editor approves.
