# INT-66 — Specific error codes + friendly Vietnamese UI errors · 2026-12-04 (Claude)

User: "các lỗi trả ra cho UI cần được tạo đúng ví dụ mật khẩu không đúng hoặc thông báo lỗi vvv không trả lỗi server hãy trả mã lỗi
và chuyển lỗi sang thân thiện với người dùng" (screenshot: CMS login with a wrong password showed "Missing or invalid access token").

Root cause: login with bad credentials returned `UNAUTHORIZED` + the same English text as a missing token; CMS `errorMessage()` and the
Client helper rendered `error.response.data.error.message`; many different situations shared `CONFLICT` / `INTERNAL`.

## Commits
`9ce98cb` scope · `a94cb11` backend + OpenAPI 0.16.0 + regenerated types · `ed491ac` CMS + Client + e2e · (this commit) deploy pin + evidence.

## Contract / backend (API 0.16.0)
- 401 `INVALID_CREDENTIALS` (login), `SESSION_EXPIRED` (any refresh failure), `INVALID_RESET_TOKEN`, `RESET_TOKEN_EXPIRED`; missing/expired
  access token stays `UNAUTHORIZED`. 403 `ADMIN_ONLY`, `CLIENT_ONLY` (role middleware stays `FORBIDDEN`).
- 409 `CONFLICT` split: `CATEGORY_NAME_TAKEN`, `CATEGORY_IN_USE`, `VIDEO_NOT_PROCESSED`, `VIDEO_DELETED`, `JOB_ACTIVE`, `JOB_FINISHED`,
  `JOB_NOT_RETRYABLE`, `JOB_NOT_CANCELABLE`, `CLIP_PROCESSING`. 422 `INVALID_IMAGE`, `TRANSCRIPT_INSUFFICIENT`, `NO_AI_HIGHLIGHTS`.
  Shared 404s split into `VIDEO_NOT_FOUND` / `CLIP_NOT_FOUND` / `CATEGORY_NOT_FOUND`. Queue failures 503 `INTERNAL` → `SERVICE_UNAVAILABLE`.
- HTTP statuses unchanged, one documented exception: `/api/search/visual` maps AI rejections to 422 `INVALID_IMAGE` and other AI errors
  (incl. a wrong AI key 401) to 503 `AI_UNAVAILABLE`, so a server-side key problem can no longer sign the user out.
- `handlers.InternalError` logs details server-side and returns a fixed message; no `err.Error()` / upstream text in any response.
- Full catalog (43 codes, status, meaning) on `Error.code` in `infra/openapi.yaml`; Go + TS types regenerated (CMS = Client).

## UI
- One `errorMessage(error, overrides?)` per app: code → Vietnamese map, per-screen overrides, fallbacks by status / network / timeout /
  cancel; never the server message or axios/English runtime text (non-axios errors shown only if they are the app's own Vietnamese text).
- Login wrong password → "Email hoặc mật khẩu không đúng."; forms reword `VALIDATION_ERROR` to their field rules; `INVALID_CURRENT_PASSWORD`,
  `EMAIL_TAKEN`, `USERNAME_TAKEN`, reset-token codes, `LIST_*` codes have their own sentences.
- CMS: Vietnamese 404 route + route `errorElement`; dashboard failure alert shows a fixed sentence (raw job log kept only in the admin
  "Chi tiết lỗi xử lý" modal — out of scope, operator diagnostics). Client: `app/not-found.tsx`, `app/error.tsx` in Vietnamese.

## Review (independent agents)
- Leak hunt + correctness review found: `verify_business_persistence.ps1` still expected `FORBIDDEN` (→ `CLIENT_ONLY`), undocumented visual
  search status remap (→ documented in OpenAPI + 422/503 responses), CMS non-axios fallback could show English runtime text (→ Vietnamese
  guard like the Client), missing Vietnamese 404/error pages in both apps (→ added), raw `error_log` on the CMS dashboard (→ fixed text).
  All fixed in `a94cb11` / `ed491ac`. Interceptors: login 401 does not trigger a refresh loop (auth URLs skipped); refresh 401 still signs out.
- Known remaining: adapter errors (AI HTTP/ffmpeg/Kafka text) still end up in `jobs.error_log`, shown raw only in the admin queue modal.

## Verified (VERIFIED-NOW)
- Go `vet` + `go test -p 1 ./...` (all packages ok, new `errors_test.go`, `TestResetPasswordInvalidTokenCode`, updated code assertions) + build.
- CMS `tsc --noEmit` + `vite build`; fixture e2e (vite preview :4183, API mocked) `cms_design` + `cms_settings_faults` + `cms_operational_search`
  + `cms_account_scope` + `cms_auth` + `cms_int59_settings_users` **85 passed** (4 opt-in skipped).
- Client `tsc` + `lint` (0 errors, 1 pre-existing warning) + `next build`; fixture e2e (:3100) `client_design` + `feed_layout` + `client_player`
  + `feed_player_ui` + `client_onboarding_layout` **104 passed** (20 opt-in skipped).
- Images built: `video-ai-{gateway,cms,client}:int66-ed491ac` (client lint/build/tsc re-run inside Linux). Pinned in
  `docker-compose.cms-completion.yml`; env hashes before = after (`deploy/deploy_before.txt` → `deploy_after.txt`).

## Not done yet
- **Live check** (wrong password on CMS and Client against the real stack): the `video-ai` stack was found stopped (databases, Kafka,
  inference exited ~46 min before deploy, not by me). The three app containers were recreated with the new images and left stopped like the
  rest of the stack; they start with the new code the next time the stack is brought up.
