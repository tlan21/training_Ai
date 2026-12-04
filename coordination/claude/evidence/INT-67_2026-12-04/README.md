# INT-67 — Genre-aware summaries: editor-confirmed football moments + news digest · 2026-12-04 (Claude)

User: "tóm tắt ngắn chỉ cần ghi nội dung ví dụ như với nội dung highlight cần tổng hợp tình huống nguy hiểm, bàn thắng phút bao nhiêu,
với tin tức thì điểm qua tin chính" → approved plan (no new model, no training): football moments from the highlight model + commentary,
news digest by MiniGPT per item. After two review rounds showed keyword labelling on ASR commentary (~73% CER on football) cannot be made
truthful, the user decided: **football labels are AI suggestions an editor confirms per moment**; **news digest kept with a review warning**.

## Commits
`74c791b` scope · `cfea3e8` user decision · `afb3fd0` backend + OpenAPI 0.17.0 + types · `202b9a3` CMS + Client + e2e · (this commit) evidence.

## Behaviour
- **Football (category bóng đá / ViT `bong_da`)**: up to 6 top-scored highlight clips (overlapping or ≤ 2 s apart merged, ≤ 60 s),
  commentary from segments whose midpoint is inside clip ±5 s and that are trusted (confidence ≥ 0.6, own TranscriptQuality ≥ 0.7).
  Suggested label from keywords with guards (negation in the same or next trusted segment, recap cues, penalty-area phrases, wishes/stats),
  minute only when the keyword segment itself says "phút N" (durations, ranges, "của hiệp", "trước/sau" rejected). Stored as
  `suggested_label` with `label=""`, `confirmed=false`; the draft summary is empty.
- **CMS**: each football moment shows the AI hint, an empty "Chọn nhãn…" select, "Dùng gợi ý", "Bỏ". Approve is disabled while any kept
  moment is unconfirmed / moments are unsaved / the summary is empty; the server rebuilds "Trong N pha nổi bật đã xác nhận: 2 bàn thắng
  (phút 23, 1:20 trong video), …" from confirmed moments (minute only if the confirmed label equals the suggestion). Hand-edited summaries
  are kept, with a mismatch warning and "Dựng lại từ mốc".
- **News**: items split on pauses/word count, chunk gate (mean confidence ≥ 0.6, every segment ≥ 0.4, Summarizable), MiniGPT one line each
  (≤ 5), lines dropped if they contain numbers or direction words (tăng/giảm/…) absent from the chunk. CMS shows "Kiểm tra lại số liệu trước
  khi duyệt" and per-line removal; "Điểm tin:" rebuilt from remaining lines.
- **Other genres** (incl. non-football sports): MiniGPT paragraph (dropped if it invents a number) + neutral "Tình huống nổi bật" moments.
- **Server guards**: PUT summary can only remove/confirm stored moments (unknown/duplicate timestamps, labels outside the 7, labels on news
  lines → 422); approve → 422 `MOMENTS_UNCONFIRMED`, 422 `SUMMARY_UNAVAILABLE` (empty), 409 `SUMMARY_CHANGED` (digest_version changed
  between check and write). Public analysis returns `PublicKeyMoment` (timestamp, text, label, quote, minute only when it matches) and only
  after approval. Regenerate: 422 `NO_AI_HIGHLIGHTS` / `TRANSCRIPT_INSUFFICIENT` / `SUMMARY_UNAVAILABLE`.

## Review history (independent agents)
- Round 1 truthfulness audit: 13 findings (labels from low-confidence ASR, double-counted replays, minutes from other segments, negation,
  total-sounding counts, invented news numbers, …) → fixed. Round 2: keyword false positives (penalty area, recaps, wishes/stats, denials two
  segments later) persisted → user decision (editor confirmation). Round 3: CMS auto-confirmed suggestions on save, public API leaked
  overridden suggestions → fixed in round 4. **Final review: no HIGH remaining**; all round-3 findings fixed with file:line evidence.
- Known limits: the summary save (not approve) has no version check (two editors saving at once: last write wins); news lines can still
  paraphrase wrongly in ways the number/direction filters miss — the editor is the last check (warning shown).

## Verified (VERIFIED-NOW)
- Go `vet` + `go test -p 1 ./...` (all packages ok) + build. New tests: `domain/digest_test.go` (genres, minutes, negation, recaps, merge,
  collapse, unique timestamps, news numbers/direction, firstSentence), `handlers/cms/digest_test.go` (confirm/remove/rebuild/approve gates,
  race → 409, public view keys), `handlers/analysis_gate_test.go`, `orchestrator/digest_test.go`.
- CMS `tsc` + `vite build`; fixture e2e (:4183) cms_design + settings_faults + operational_search + account_scope + auth + int59 **91 passed**.
- Client `tsc` + `lint` (0 errors, 1 pre-existing warning) + `next build`; fixture e2e (:3100) client_design + feed_layout + client_player +
  feed_player_ui + onboarding **110 passed**. e2e `tsc` clean.

## Pending (stack stopped)
- Real-Mongo `adapters/mongo/store_test.go` (new fields, digest_version, conditional Approve incl. legacy docs without the field).
- Deploy gateway/CMS/Client and live check: regenerate drafts for existing videos (manifest before/after; drafts are not public), confirm
  labels in the CMS, approve one video, verify the public analysis.
