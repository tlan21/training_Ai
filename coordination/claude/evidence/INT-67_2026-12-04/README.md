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

## Live 2026-12-09 (VERIFIED-NOW) — user "làm INT-67" → chose own QA videos (real data untouched)
Stack: gateway `int69-efb1afb`, CMS `int68-b405c01`, Client `int70-64c67dc`, AI `ai-v3.3-f6bc07f`. Spec `e2e/int67_summary_live.spec.ts`
(opt-in `E2E_INT67_LIVE=1`): uploads `CLAUDE-QA-INT67-<ts>-bongda` (V.League 5 min) + `-tintuc` (news 250 s) through the CMS API, no users
created (admin@local), deletes both in afterAll. Run 4 **3 passed** (`live/run4.log`, `live/steps.json`):
- Pipeline drafts: football `digest_genre=match`, 1 moment @174 s, suggested "Tình huống nổi bật", `confirmed=false`, summary empty; news `news`.
- Football: category Bóng đá → regenerate 200 (moment unconfirmed); public analysis before approval: no summary, no moments; API approve
  while unconfirmed → **422 `MOMENTS_UNCONFIRMED`**. CMS (`cms-football-draft-1440.png`): AI hint + "Chưa xác nhận" + "Chọn nhãn…";
  label chosen + "Lưu bản nháp" → summary rebuilt "Trong 1 pha nổi bật đã xác nhận: 1 tình huống nổi bật." (`cms-football-confirmed-1440.png`)
  → "Duyệt nội dung" 200 → public summary = CMS summary, public moment has label/quote/text/timestamp only (no `suggested_label`/`confirmed`);
  Client shows summary + moment 02:54 (`client-football-approved-1440.png`).
- News: Tin tức → regenerate 200 "Điểm tin:" 1 line; CMS shows "Kiểm tra lại số liệu trước khi duyệt" (`cms-news-draft-1440.png`); approve
  200 → public = 1 line, Client screenshot. (Only 1 line, so the drop-a-line path was not exercised live; covered by `digest_test.go`.)
- Cleanup: 2 × DELETE 204 every run. `live/preservation_after.json` **PASS** (0 problems, 0 containers changed); extras = 8 soft-deleted
  QA video/job rows (4 runs × 2), 0 objects / Mongo docs / vectors left.
- Runs 1–3 failed on the test harness, not the app (`run1..3.log`, `steps_run1..3.json`): Playwright browsers were gone from
  `%LOCALAPPDATA%\ms-playwright` (reinstalled `--only-shell chromium`); the CMS opened at `127.0.0.1:5173` while its build calls
  `localhost:8000`, so current Chromium treats `cms_refresh` as a third-party cookie and drops it → every `page.goto` lands on login. Spec now
  uses `localhost:5173`. **Ops note:** admins opening the CMS via `127.0.0.1` get the same logout-on-reload; use `localhost`.

### Quality findings (not regressions — the editor gate is the designed safeguard)
- Football quote comes from ASR on a low-quality transcript (CMS flags "CHẤT LƯỢNG THẤP · 63%"): public moment text "Tình huống nổi bật:
  CỦA TẬT". Per-segment gates pass on 2 Vietnamese syllables; the editor can drop a moment but cannot edit or hide its quote.
- News digest is not grounded: the same 250 s video gave a different MiniGPT line each run (run1 "doanh nghiệp nhỏ … vay vốn", run2 "Tiền đạo
  Nguyễn Công Trờ …", run4 "Sở GD&ĐT tỉnh Ninh Bình … HIV/AIDS … (huyện An Giang," — truncated mid-sentence; pipeline draft of run4 had 0 lines).
  Number/direction filters do not catch invented names/places; only the editor's review (warning shown) prevents publishing it.
