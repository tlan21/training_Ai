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

## Còn lại (cần stack Docker)
1. Real-PG: `adapters/pg` test + truy vấn mới (migration 011 trên DB test).
2. Áp `infra/postgres/migrations/011_user_highlights.sql` lên DB đang chạy (manifest trước/sau).
3. Build + triển khai gateway và client; kiểm MinIO trả CORS cho form POST từ origin Client.
4. Live: 1 video bóng đá tải lên → highlight MP4 phát được; user khác không thấy; không xuất hiện ở feed/search/CMS; xóa → MinIO + DB sạch.
