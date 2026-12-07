# INT-68 — Trợ lý AI phía Client: tìm video + highlight cá nhân · 2026-12-07

Yêu cầu user: "tạo thêm tính năng chatbot AI ở phía client" → "trợ lý tìm video và tạo video highlight cho riêng user" →
"user tải video trong chat bot và chat bot xử lý sau đó trả lại video highlight cho user" → "hãy bắt đầu thực hiện".
Không train model mới (dùng 6 model đang chạy); CMS không đổi UI.

## Commits
- `e0119f4` scope + tracker · `908d3e0` backend + OpenAPI 0.18.0 + migration 011 · `3ec3670` Client + e2e fixture.

## Thiết kế (tóm tắt — chi tiết trong OPEN_TASKS INT-68)
- Tải lên: gateway ký MinIO POST policy (key cố định, `Content-Type` bắt đầu `video/`, cỡ 1..file_size đã khai ≤ 500 MB, 1 giờ);
  trình duyệt POST thẳng lên MinIO. Lý do: proxy rewrite của Next 16 (`router-server.js` → `cloneBodyStream`) giữ cả body trong RAM
  và mặc định cắt ở 10 MB (`proxyClientMaxBodySize`).
- Riêng tư: `videos.visibility='private'`; lọc ở `GetProcessed`, `List` (search), `ListPublicPage`, interactions, CMS video/clip/job/overview/
  alerts, product export. Publish CMS bị chặn vì dùng `GetProcessed`. Runner bỏ Milvus/thumbnail, ASR, tóm tắt, gợi ý danh mục; > 30 phút → lỗi.
- Ghép: đoạn AI điểm cao nhất tới ≤ 180 s → clip nháp thuộc user → worker cắt sẵn có. Trạng thái suy ra lúc đọc.
- Giới hạn: 3 lần/24 h/user (tính cả bản đã xóa), ≤ 5 job riêng đang chạy toàn hệ thống (429), xóa sau 7 ngày (quét mỗi giờ) hoặc user tự xóa.
- Trợ lý tìm: luật tiếng Việt phía Client (không LLM) → `/api/search` (từ khóa) hoặc `/api/videos` (danh mục + mới nhất/xu hướng).

## Kiểm thử (VERIFIED-NOW, 2026-12-07)
- `cd backend && go vet ./... && go test ./...` → tất cả package `ok` (mới: `domain/user_highlight_test.go` chọn đoạn + bảng trạng thái;
  `orchestrator/private_test.go` nhánh riêng tư + quá 30 phút; `handlers/user_highlights_test.go` luồng tạo→tải→start→ghép→ready,
  user khác 404, không lộ ở List/GetProcessed/ListCMS/ListPublicPage, quota 3 + xóa không hoàn quota, hàng đợi 5, sweep;
  `gen/spec_test.go` contract 0.18.0). Lưu ý: test `adapters/pg` cần Postgres thật — chưa chạy (stack tắt).
- Types: `oapi-codegen v2.8.0` → `internal/gen/api.gen.go`; `openapi-typescript 7.13.0` → Client = CMS (`cmp` giống nhau); CMS `tsc --noEmit` sạch.
- Client: `tsc --noEmit` sạch; `lint` 0 lỗi (1 cảnh báo có sẵn ở AppNav); `next build` tạo đủ artifact (`.next/BUILD_ID`, `/assistant`
  prerender) nhưng lệnh thoát 1 vì bước kiểm bảo mật của Next.js sau build in khuyến nghị chạy `next upgrade --agent=security` — KHÔNG chạy, chờ user.
- Fixture e2e (`next start -p 3100`, API + MinIO giả lập): `client_assistant.spec.ts` **5 passed** (390 + 1440: ý định → đúng query;
  form tải lên đủ trường policy, file cuối, không header Authorization; ready → phát + tải; xóa; lỗi quota/tệp không phải video/highlight thất bại);
  bộ cũ client_design + client_player + feed_layout + feed_player_ui + client_onboarding_layout **110 passed / 20 skipped**.
- Ảnh: `assistant-search-390.png`, `assistant-search-1440.png`, `assistant-ready-390.png`, `assistant-ready-1440.png`.

## Live (VERIFIED-NOW, 2026-12-07, user: "bật docker và build kiểm tra")
- Stack bật lại (Docker Desktop; toàn bộ container tự khởi động, healthy). Baseline `live/preservation_before.json` (198 video, 80 clip,
  51 user, 0 job đang chạy; hash hàng bỏ qua cột mới `visibility`).
- Migration 011 áp lên DB đang chạy, chạy lại lần 2 vẫn OK; 198 video = `public`.
- Real-PG (container tạm trong mạng `video-ai_default`, DSN từ env gateway, không in): toàn bộ `adapters/pg` PASS, gồm
  `TestUserHighlights_RealPrivateFilteringAndRepository` (`b405c01`). Real-Mongo `adapters/mongo` PASS (phần treo của INT-67).
- Image overlay (mẫu INT-66, `deploy/Dockerfile.*`): `video-ai-gateway:int68-b405c01` (binary host), `video-ai-cms:int68-b405c01` (tsc + vite build host),
  `video-ai-client:int68-6863fe4` (lint + build + tsc trong Linux). Pin `docker-compose.cms-completion.yml`; `up -d --no-deps --no-build`
  với env-file rỗng + AI key từ container inference (không in). Hash env trước = sau (`deploy/deploy_before.txt` → `deploy_after.txt`); `/openapi.json` 0.18.0.
- Lần live đầu: tải 89 MB từ trình duyệt treo (request MinIO status -1 trong trace). curl cùng form → 204 trong 1,5 s, CORS
  `Access-Control-Allow-Origin: http://localhost:3000` → nguyên nhân là Playwright tracing ghi thân request lớn. Cùng lúc phát hiện policy đã có
  trường `Content-Type: video/` → Client gửi trùng; sửa `6863fe4` (chỉ gửi loại thật 1 lần) + fixture kiểm đúng 1 trường; deploy client.
- `e2e/client_assistant_live.spec.ts` (`--trace off`) **3 passed** (`live/steps.json`, `live/run_live.log`): video thật V.League 5 phút 89 MB
  (bản sao chỉ đọc từ MinIO `vid_dmlfc92ipi6w`) → POST thẳng MinIO 204 trong 13,4 s, CORS đúng → `start` 202 → ready sau ~1,9 phút
  → `<video>` trình duyệt duration 7 s = `highlight_seconds`; user khác 404 (GET/DELETE/list rỗng); `/api/search` + `/api/videos` không có;
  chủ xóa → 404. Kiểm thêm: file clip ghép `clips/clp_…mp4` NoSuchKey, Mongo 0 doc, video gốc/âm thanh không còn trong MinIO.
- Highlight chỉ 7 s: model đề xuất đúng 1 đoạn (174–181 s, điểm 56,9) cho chính video này trong CMS (điểm max 61,7, ngưỡng 51, 9 giây vượt ngưỡng) —
  chức năng đúng, độ dài do model. Hướng cải thiện chờ user quyết.
- Dọn: highlight QA xóa qua API (cũng kiểm xóa bản giữ chỗ đã tải nhưng chưa start), rồi xóa 4 hàng video QA (đã `deleted`) + 5 tài khoản QA.
  `live/preservation_after.json`: mọi hàng/doc/object/vector gốc giữ nguyên; 8 `user_interactions` mới (490–497) là của tài khoản thật
  "khoa minh" xem clip lúc 16:01–16:09 (user đang dùng app) — không phải dữ liệu QA, giữ nguyên. Container đổi: gateway/cms/client (deploy),
  milvus (tự restart 1 lần 16:23 trong lúc xử lý, image/env không đổi, healthy, 6.572 vector đủ — nghi RAM thấp).
- INT-66 live (`e2e/int66_wrong_password_live.spec.ts`) 4 passed — xem `evidence/INT-66_2026-12-04/live/`.
