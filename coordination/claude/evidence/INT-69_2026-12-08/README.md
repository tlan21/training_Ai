# INT-69 — Highlight cá nhân quá ngắn: lấp thêm theo điểm từng giây · 2026-12-07/08

User: sau live INT-68 (video V.League 5 phút → model chỉ đề xuất 1 đoạn 7 s) → "2 duyệt" (lấp tới ~60 s, không train lại).

## Thay đổi
- `domain.FillHighlight`: nếu có ≥ 1 đoạn AI và tổng < 60 s → thêm cửa sổ 10 s quanh các giây điểm cao nhất (score > 0) chưa nằm trong đoạn
  đã chọn, gộp + kẹp [0, duration], tới khi ≥ 60 s. Không có đoạn AI → giữ nguyên (vẫn `NO_AI_HIGHLIGHTS`). Gọi trong `userhighlight.Compile`.
- OpenAPI 0.18.1: chỉ ghi rõ hành vi (không đổi field/path/status). Commit `efb1afb`.

## Kiểm thử
- Go vet + `go test ./...` PASS; `TestFillHighlight` (thứ tự điểm, không trùng, kẹp biên, video 40 s, đủ dài giữ nguyên, không đoạn AI, điểm 0)
  + `TestUserHighlightCompileFillsShortHighlight` (7 s → 60–70 s, giữ đoạn AI). Types Client = CMS (chỉ comment), tsc sạch.
- Deploy gateway `video-ai-gateway:int69-efb1afb` (overlay INT-66), env hash không đổi, `/openapi.json` 0.18.1 (`evidence/INT-68_2026-12-07/deploy/deploy_after.txt`).
- Live 2026-12-08 sau khi user khởi động lại máy (C: 12 GB trống): `e2e/client_assistant_live.spec.ts` với `INT68_MIN_SECONDS=60`
  **3 passed** (`live/steps.json`): cùng video V.League 89 MB → tải thẳng MinIO 204 (2,8 s, CORS đúng) → ready sau ~1,7 phút →
  `highlight_seconds` **63** (trước 7), trình duyệt phát 63 s; user khác 404, không ở search/list; chủ xóa → file clip, video gốc, âm thanh NoSuchKey.
- Dọn: 1 video QA + 2 tài khoản QA. `live/preservation_after.json` **PASS** (0 vấn đề, 0 container đổi).
- Ghi nhận: 2 highlight của tài khoản thật "khoa minh" tạo 2026-12-07 16:30 (trước INT-69: một video 10 s → NO_AI_HIGHLIGHTS, một video V.League
  → highlight 7 s theo logic cũ). Không đụng tới; highlight đã ghép không tự ghép lại — muốn bản 60 s thì xóa rồi gửi lại video.
