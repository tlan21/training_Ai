# OPEN checklist — Claude hoàn tất backlog ứng dụng (HO-05 / D28)

Ngày giao: **2026-11-02**. User: "hãy giao cho claude thực hiện nốt phần còn lại tạo 1 checklist open phía claude để claude hoàn tất".
**Execution owner = CLAUDE** cho toàn bộ 32 task bên dưới; INT-10 chỉ giữ sổ hoãn, không kích hoạt lại.
**Assignment = ASSIGNED / ACK_PENDING**. Các ô mở và status là tại thời điểm bàn giao, chưa chứng minh Claude đã nhận hoặc hoàn tất.
Codex dừng triển khai backend/CMS/Client/infra/E2E trong phạm vi này. Ngoại lệ sole-writer trong `coordination/README.md` §1 thắng bảng ownership cũ và quy tắc riêng hai làn cho đúng backlog này.

## Nhận việc trên làn Claude

1. Đúng worktree `E:/traning_ai`, branch `claude/ai-core`; kiểm `git status --short` và đọc startup theo luật làn mình.
2. Đọc trực tiếp bản bàn giao đã commit, không cần chờ push/master:

   ```powershell
   git show codex/integration:coordination/README.md
   git show codex/integration:coordination/codex/HANDOFF_OUT.md
   git show codex/integration:coordination/claude/OPEN_TASKS.md
   git show codex/integration:coordination/codex/TASKS.md
   git show codex/integration:coordination/codex/SESSION.md
   git diff --stat HEAD...codex/integration
   ```

3. Nhận checkpoint bằng merge thông thường `git merge codex/integration` trên branch Claude khi tree sạch và đã kiểm diff; không reset/stash/force hoặc sửa trực tiếp worktree Codex. Có conflict/dirty work chưa rõ owner thì dừng phần nhận đó, ghi chính xác blocker. Không merge master/push remote nếu chưa được user yêu cầu.
4. Append **RE:HO-05** trong `coordination/claude/HANDOFF_OUT.md`: đã nhận owner, những task/gate bị chặn, task đầu tiên. Cập nhật SESSION/TASKS Claude trỏ checklist này; giữ ID INT gốc, không sao chép thành 32 ID AI.
5. Mỗi lần chỉ 1 task IN_PROGRESS. Bắt đầu INT-50 bằng kiểm điều kiện QA/deploy CMS; nếu policy còn chặn thì ghi đúng lệnh và lý do, chuyển đối chiếu REVIEW hoặc phần UI độc lập. Không nhờ agent/cổng/container khác để vượt chặn.

## Tiêu chí đóng từng dòng / bằng chứng kế thừa

- Acceptance và dependency đầy đủ từng ID vẫn ở `coordination/codex/TASKS.md` (snapshot a317c3c trước bàn giao); không giảm acceptance để tick ô. Mỗi dòng dưới đây là next action còn lại, không thay thế acceptance gốc.
- Khi bắt đầu, ghi Owner CLAUDE / Status / Depends on / Acceptance / Changed files / Commits / Evidence / Next action trong khối tương ứng tại tracker Claude hoặc thêm ngay dưới dòng checklist này. Khi xong, tick ô và ghi lệnh, exit/result, đường dẫn bằng chứng mới `coordination/claude/evidence/<INT-id>_<date>/`, commit; task bị chặn giữ BLOCKED và nêu điều kiện mở.
- Dùng bằng chứng lịch sử hợp lệ trước khi viết lại/chạy lại. REVIEW không mặc định thiếu code; chỉ DONE khi acceptance và release gate tương ứng đủ chứng cứ. Build/fixture PASS không thay kiểm tích hợp thật. Không tự tick INT-10.
- UI dùng đúng Stitch/CẮT-list, Design Parity 10 mục tại 390×844 và 1440×900; xem cả loading/empty/error/disabled và từng click trong scope, đặc biệt Settings. Không thêm tab Settings chưa được duyệt.
- Gate theo thay đổi: Go vet/test/build, CMS tsc/build, Client tsc/lint/build; integration/E2E thật cho luồng thay đổi. AI-API v3.0 giữ nguyên, sản phẩm OpenAPI-first/regenerate types trước triển khai field mới. Không tạo dữ liệu AI hoặc nhãn đánh giá giả.
- Mỗi checkpoint: Lane claude / Changed / Verified / Contract touched / Next safe task. Khi toàn bộ phần có thể làm xong, RE:HO-05 tổng kết task DONE, task còn BLOCKED/DEFERRED, bằng chứng và commit; chỉ trả sole-writer cho Codex bằng handoff rõ ràng.

## Mốc runtime và phần đã xong — không làm lại

- HC-19 / INT-57 DONE, publish INT-58 tại **a317c3c**. AI `video-ai-inference:ai-v3.0-48735ff`, exact ID `sha256:f62671e78fd8bb4ba9fad3fb743ea4ab3aeb76723e76abd821afe0c336837b81`, 6 model thật, stub_mode=false, dependencies={}; checkpoint mount hiện có :ro. Không build AI hoặc đổi checkpoint để hoàn thiện app.
- Runtime AI nằm trong `docker-compose.inference.yml`; stack duy nhất `video-ai`, thêm `docker-compose.cms-completion.yml` khi kiểm cấu hình đang chạy. Gateway/CMS **int50-74344bb**, Client **int36-c4de07e**, ingest **int23-fa8a382**. Đây là mốc lịch sử đã kiểm; xác minh runtime hiện tại trước khi thao tác.
- CMS empty-AI-title source **7c7dd74** chưa được triển khai. Migration006 đã áp 2 lần, cancellation/CAS/stage-bound acknowledgment đã deploy; không chạy lại migration hoặc rewrite chỉ vì tracker cũ ghi pending.
- `coordination/codex/verification/INT-57.md`: official 4-video parity maxdiff0.0, actual new-upload E2E1PASS16.8s; 10 backend vectors/thumbnails, 3 ASR segments, summary draft, threshold51, visual ownTOP1 **0.99206525**, own cleanup và dữ liệu gốc preserved. 0 lời gọi 4 route /v1 đã gỡ. `INT-58.md` và gate logs/liveJSON là bằng chứng release. HC-19 Claude đã ACK.
- Baseline sau INT-57: 120 video/62 clip/51 user/10 category/120 job/67 interaction/8 setting; Mongo5+5, MinIO97 raw/52 clip/550 thumbnail, Milvus671 vector. Không xem các số này là đo mới. Không xử lý lại video cũ, drop collection hoặc xóa dữ liệu gốc; test chỉ sở hữu dữ liệu mới của mình, ghi manifest trước/sau và phục hồi flags.
- QA8screen/global4flags từng bị automatic approval review chặn; bounded HC-19 đã được duyệt và chạy riêng, không thay thế quyền/acceptance toàn batch. Không lách policy. Không dừng PID3392 cũ hoặc Client3000; luôn kiểm PID/port/command. Cần QA3100 thì dùng đúng phạm vi/lệnh đã duyệt, không launcher/cổng thay thế.
- Không in/commit key, đọc AI_SERVICE_KEY chỉ trong RAM. Kiểm dung lượng trước build/image; lần gần nhất E rất ít trống, không tải/copy checkpoint/dependency lớn.

## Checklist thực thi — 32 ID kế thừa

Việc AI đang mở sẵn trên làn Claude vẫn theo tracker Claude: AI-05 REVIEW (phần §7 chờ quyết định), AI-12 phụ thuộc dữ liệu/INT-15 và gate D19, AI-04 phụ thuộc phần cứng RTX3060. Không gộp chúng thành 32 task INT, không tự thay quyết định D23 về dừng cải thiện ASR/MiniGPT cho MVP. Chỉ đóng blocker khi có điều kiện và bằng chứng thật.

Nguồn: TASKS.md + SESSION.md, đối chiếu checkpoint INT-50/52…57. **32 task chưa DONE**:10PARTIAL,4BLOCKED,16REVIEW,1TODO,1DEFERRED. Publish INT-58 đã DONE nên không nằm trong danh sách; không tự nâng/hạ trạng thái nghiệm thu.

HC-19/INT-57 đã DONE: inference v3.0/không storage dependencies, full4video parity0.0, actual new-upload/search E2E16.8s, originaldata/15othercontainers preserved. Claude ACK HC-19 và không có handoff AI mới. Không làm lại các phần này.

## Ưu tiên 1 — Hoàn tất nghiệm thu CMS

| Check | Task | Status | Việc còn thực sự cần làm |
|---|---|---|---|
| [x] | INT-50 | DONE (Claude 2026-11-03: real QA 8 màn + Settings 390/1440 PASS (run 9 11/11), bảo toàn PASS; phần Stitch 10 mục hoàn tất qua INT-05) — `coordination/claude/evidence/INT-50_2026-11-02/README.md`, `coordination/claude/evidence/INT-05_2026-11-02/README.md` | Final8screen+Settings realQA/faults/390×844 và1440×900/10itemStitch; triển khai riêng bản CMS sửa emptyAI-title7c7dd74 trước khi kiểm. Action QA rộng trước đây bị automatic approval review chặn, còn cần explicit approval; HC-19 chỉ cấp scope upload/search riêng đã xong. |
| [x] | INT-41 | DONE (Claude 2026-11-02, VERIFIED-NOW live: 4 tổ hợp, snapshot, skipped_stages, retry giữ snapshot, Queue/Settings UI) — `coordination/claude/evidence/INT-50_2026-11-02/README.md` | Chứng minh đủ4tổ hợp auto-highlight/auto-subtitle trên API/AI thật, skipped stages/snapshot/retry và UIQueue/Settings. Code đã có; không triển khai lại từ đầu. |
| [x] | INT-42 | DONE (Claude 2026-11-02, VERIFIED-NOW live: invalid ingest, log lỗi, retry, cancel, retry sau xóa 409) — `coordination/claude/evidence/INT-50_2026-11-02/README.md` | Live invalid ingest/failure/retry/cancel/deleted-source guards; đối chiếu job/video nhất quán và browser. PG/cancel source tests đã có. |
| [x] | INT-43 | DONE (Claude 2026-11-02, VERIFIED-NOW live: search/date/selection; phân trang server qua bộ lọc Đã xóa (trang 2 = request page=2, bỏ chọn khi đổi trang); xóa hàng loạt video + ẩn hàng loạt clip chỉ gửi đúng ID đang hiển thị) — `coordination/claude/evidence/INT-50_2026-11-02/README.md` | Global search/filter/pagination thật ở Video và thư viện, kiểm selection/bulk-action không dùng ID ẩn/cũ. Source đã có trong gateway/CMS74344bb. |
| [x] | INT-44 | DONE (Claude 2026-11-02, VERIFIED-NOW live: CRUD + keywords, gán qua modal, 409 + toast, xóa chưa dùng 204, toggle quy tắc; user 2026-11-02 chọn cho phép xóa danh mục chỉ còn video đã xóa → gateway int50-83bacd4, live 204) — `coordination/claude/evidence/INT-50_2026-11-02/README.md` | Live categoryCRUD: referenced409/toast rõ ràng, unuseddelete, keyword/rule persistence. FK mapping đã có và PG tests PASS; không viết lại lỗi đã sửa. |
| [x] | INT-47 | DONE (Claude 2026-11-02, VERIFIED-NOW live 1440+390: login/refresh/logout, users chỉ đọc, không recovery/role) — `coordination/claude/evidence/INT-50_2026-11-02/README.md` | Browser thật login/refresh/logout/usersreadonly/provisionedaccounts và không còn CMS recovery/role editing. Public Client recovery còn giữ theo scope. |
| [x] | INT-49 | DONE (Claude 2026-11-02, VERIFIED-NOW live: Dashboard = API, đổi tháng, báo cáo, category counts, job policy, editorial priority, review persistence) — `coordination/claude/evidence/INT-50_2026-11-02/README.md` | Final live readmodels/metrics/globalfilters/categorycounts/MinIObytes/jobpolicy/editorial/review persistence. Migration006 đã áp2lần và app74344bb đã deploy; không áp/deploy lại chỉ vì dòng tracker cũ. |

Các hạng mục trên là một batch nghiệm thu liên quan, không phải bảy lần triển khai độc lập. Chỉ đóng từng task khi acceptance tương ứng có bằng chứng, giữ nguyên dữ liệu gốc và hoàn nguyên cấu hình/ownQA artifacts.

## Ưu tiên 2 — Giao diện và hoàn thiện phần còn lại của MVP

| Check | Task | Status | Việc còn lại |
|---|---|---|---|
| [x] | INT-04 | DONE (Claude 2026-11-03: player theo Stitch — controls/heatmap/pulse, fullscreen trùng, controls + phụ đề xếp dưới không đè ở 390, seek 3px + thumb 12px, tooltip 'Độ nóng'; client `int06-387ec2a`, regression 96/96) — `coordination/claude/evidence/INT-06_2026-11-02/README.md` | Đối chiếu controls/player và phần contract/UI còn trong scope; nguồn phát/functional playback đã PASS. |
| [x] | INT-05 | DONE (Claude 2026-11-03: Stitch parity 8 màn + quyết định owner + L items; mục cuối 'N phút trước' qua API 0.9.0 `category_assigned_at`; CMS `int09-32083e5`, fixture 78 PASS) — `coordination/claude/evidence/INT-05_2026-11-02/README.md`, `coordination/claude/evidence/API-0.9.0_2026-11-03/README.md` | Full CMS Design Parity theoStitch/CẮT-list ở390/1440, các state/widget và phần cuối INT-50. |
| [x] | INT-06 | DONE (Claude 2026-11-03: batch Stitch 8 màn, quyết định owner, player L, API 0.9.0: view_count feed, search inline header, lọc clip theo danh mục; client `int09-32083e5`, regression 97 PASS) — `coordination/claude/evidence/INT-06_2026-11-02/README.md`, `coordination/claude/evidence/API-0.9.0_2026-11-03/README.md` | Full Client Design Parity: cùng dữ liệu deterministic/current/reference, đo sai lệch cụ thể trước khi sửa. Các scoped feed/discovery fixes đã DONE. 2026-11-03 Claude: batch Stitch 8 màn (2a8f9e1…a52a911, client `int06-a52a911`), regression 96/96 PASS, QA viewer đã xóa; quyết định owner đã áp dụng 2026-11-03 (giữ 1–3,5; mục 4 theo Stitch, client `int06-73b13e3`; 6–7 hoãn vì cần đổi API); L items player xong 2026-11-03 (client `int06-387ec2a`); còn: `view_count` feed công khai + mục 6–7 (cần đổi API, owner hoãn). |
| [x] | INT-14 | DONE (Claude 2026-11-03: `/api/videos` 500 sửa, discover theo Stitch, `/api/feed?category_id` + view_count (0.9.0), cursor gắn danh mục, real-PG PASS) — `coordination/claude/evidence/API-0.9.0_2026-11-03/README.md` | Phần presentation/fullClientparity theoINT-06; popularity/pagination/metadata/transport đã có bằng chứng, không viết lại ranking/pagination. 2026-11-03 Claude: sửa `/api/videos` 500 (scan thiếu `editorial_priority`, 1b719aa, gateway `int06-d41fe71`); discover hero link/meta theo Stitch; còn: lọc danh mục cho clip (API), `view_count` feed công khai. |
| [x] | INT-38 | DONE (Claude 2026-11-02: heatmap 'Ngưỡng AI > 51%' live 1440+390; thiết kế chung ⇒ INT-05) — `coordination/claude/evidence/INT-50_2026-11-02/README.md` | Reportedthreshold51 đã chứng minh qua actualnewupload/CMSAPI trongINT-57; còn đối chiếu actualCMSheatmap/design cùngINT-50, không còn chờ image/releaseAI. |

Settings trong scope hiện tại là tab Cấu hình AI: executionflags/actualbuckets/dirtyguard/model-ownedthreshold. Ba tab Settings còn disabled không được tự mở rộng thành email/security infrastructure. Không có scope thêm training/detection/translation/role editor.
**Mở rộng bởi INT-59 (user duyệt 2026-11-12)** — chỉ đúng phạm vi dưới đây; role editor, tạo/khóa/xóa tài khoản, email/push vẫn ngoài scope.

### INT-59 — CMS Settings 3 tab + Users đặt lại mật khẩu (user duyệt 2026-11-12)

| Trường | Giá trị |
|---|---|
| Owner | CLAUDE (làn ứng dụng; phiên training song song không đụng path này) |
| Status | [x] **DONE** (Claude 2026-11-12, VERIFIED-NOW: Go vet/test, real-PG 12/12, CMS tsc/build, fixture 390/1440 6/6, live 3/3 on `int59-b0959f5`, manifest trước = sau) — `coordination/claude/evidence/INT-59_2026-11-12/README.md` |
| Depends on | INT-47/INT-50 (DONE) — mở rộng phạm vi đã khóa ở đó |
| Quyết định user | Users: **không phân role, không tạo/khóa/xóa tài khoản**; admin **đặt lại mật khẩu** cho tài khoản khác. Xóa tài khoản: **không cho**. Users **chỉ admin**. Settings mở **Cài đặt chung, Thông báo (trong app), Bảo mật: đổi mật khẩu, Bảo mật: phiên đăng nhập**. Stitch chỉ có thiết kế tab Cấu hình AI → 3 tab mới dùng lại component/token của tab đó. |
| Contract | OpenAPI-first `infra/openapi.yaml` (minor bump) → regenerate `backend/internal/gen` + `cms/src/api-types.ts` trước code. Không migration (system_settings key-value; mặc định đọc bằng coalesce). |

Acceptance:
1. **Users (admin only)** — `GET /api/cms/users` và `POST /api/cms/users/{id}/password` `{new_password ≥8}` chỉ role admin, server trả 403 cho editor; sidebar/route CMS ẩn và chặn Users với editor. Đặt lại mật khẩu: hash bcrypt cost 12 như auth hiện có, thu hồi **mọi** refresh session của user đích; không áp cho chính mình (409 → dùng tab Bảo mật); 404 user không tồn tại. Không trả hash/password trong response.
2. **Cài đặt chung (admin ghi)** — `system_name` (1–60 ký tự, mặc định "AI Video CMS", hiển thị sidebar + `document.title`), `display_timezone` (enum Asia/Ho_Chi_Minh, Asia/Bangkok, Asia/Singapore, Asia/Tokyo, UTC; mặc định Asia/Ho_Chi_Minh; mọi giờ hiển thị `fmtISO` dùng múi này). Bỏ "số dòng mỗi trang" (đang cố định trong từng API list — đổi cần sửa mọi endpoint; ghi rõ, làm khi user yêu cầu).
3. **Thông báo trong app (admin ghi)** — `notify_failed_jobs`, `notify_uncategorized_videos` (bool, mặc định true). Chuông TopBar hiện badge = tổng các cảnh báo đang bật, popover liệt kê từng loại kèm link (job lỗi → `/queue?status=failed`; video đã xử lý chưa gán danh mục → `/videos?status=processed`); cả hai tắt → không badge, popover ghi "Đã tắt thông báo". Số liệu thật từ metrics (thêm `uncategorized_videos`). Không email/push.
4. **Bảo mật: đổi mật khẩu (mọi tài khoản CMS, của chính mình)** — `POST /api/cms/me/password` `{current_password, new_password ≥8, khác cũ}`; sai mật khẩu hiện tại → 422 (không 401 để không kích hoạt refresh/logout); thành công thu hồi các phiên khác, giữ phiên hiện tại.
5. **Bảo mật: phiên đăng nhập** — `session_ttl_days` (1–30, mặc định 7, admin ghi) áp cho refresh token + cookie của **phiên mới** (auth dùng chung nên áp mọi tài khoản; ghi rõ trên UI). `POST /api/cms/me/sessions/revoke-others` → `{revoked}` đăng xuất mọi thiết bị khác của chính mình.
6. `PUT /api/cms/settings`: trường mới (chung/thông báo/phiên) chỉ admin (editor gửi → 403); cờ AI giữ hành vi cũ. Key AI luôn mask. Giới hạn đã biết: access JWT 15 phút còn hiệu lực tới hết hạn sau khi thu hồi phiên.
7. Gate: Go vet/test/build; CMS `tsc --noEmit && build`; integration Postgres thật (settings mới, reset/đổi mật khẩu, thu hồi phiên); browser thật trên stack (đổi tab, lưu, reset mật khẩu tài khoản test, đăng nhập lại bằng mật khẩu mới, 403 editor); Design Parity 390×844 + 1440×900 gồm loading/empty/error/disabled. Dữ liệu test chỉ tài khoản QA tự tạo (manifest trước/sau, dọn sạch, khôi phục mọi setting về giá trị ban đầu).

Evidence: `coordination/claude/evidence/INT-59_2026-11-12/`. Commits: `7612400` scope · `24307ab` contract 0.11.0 · `bd6c294` backend · `b0959f5` CMS/e2e · commit evidence/deploy pin kế tiếp.
Runtime: gateway + CMS `int59-b0959f5` (overlay trên int11 — C: gần đầy, xem README); AI/orchestrator/cutter/client không đổi.

### INT-60 — Rà soát CMS/Client theo thay đổi + model mới nhất; CMS hiện phiên bản model AI (user 2026-11-13: "Làm đầy đủ")

| Trường | Giá trị |
|---|---|
| Owner | CLAUDE |
| Status | [x] **DONE** (Claude 2026-11-13, VERIFIED-NOW: inference pytest 65, Go vet + test 16 pkg, CMS/Client tsc, CMS build, fixture CMS 79/79, live 2/2 @1440+390, env hash trước = sau) — `coordination/claude/evidence/API-0.12.0_2026-11-13/README.md` |
| Rà soát | 6 checkpoint `ai-core/checkpoints` = SHA contract §1 = file mount trong container; CMS/Client `api-types.ts` trùng OpenAPI 0.11.1 (sinh lại không diff); 3 path mới 0.11.0 chỉ CMS → Client không đổi UI. Thiếu duy nhất: CMS không biết checkpoint nào đang chạy. |
| Thay đổi | AI-API v3.3 `/health.models[]` (chỉ thêm) → API 0.12.0 `SystemHealth.ai_models` → CMS Dashboard "Model AI" + popover "Trạng thái hệ thống" hiện 6 model + SHA rút gọn (SHA đầy đủ khi rê chuột). |

Commits: `e47c9c8` AI-API v3.3 · `fd0161d` API 0.12.0 + types · `f6bc07f` CMS UI · commit evidence/deploy pin kế tiếp.
Runtime: inference `ai-v3.3-f6bc07f`, gateway + CMS `api012-f6bc07f` (overlay, rollback = `ai-v3.0-48735ff` / `int59-3c3b33b`); client/orchestrator/cutter không đổi.

### INT-61 — Client: thích / xem sau / danh sách riêng / chia sẻ / tốc độ phát / thư viện đầy đủ (user 2026-11-13)

| Trường | Giá trị |
|---|---|
| Owner | CLAUDE |
| Status | [x] **DONE** (Claude 2026-11-13, VERIFIED-NOW: Go vet/test 16 pkg, real-PG 15/15, client tsc/lint/build, fixture 94/94, live 3/3 @1440+390, manifest trước = sau) — `coordination/claude/evidence/INT-61_2026-11-13/README.md` |
| Yêu cầu user | "hoàn thành các tính năng phía client … trang chủ: yêu thích, lưu danh sách xem sau, chia sẻ; khám phá: frame video thiếu tốc độ phát, thêm vào xem sau; lịch sử xem: video đã thích, danh sách xem sau, lịch sử xem, Danh sách của tôi … hoàn thiện toàn bộ các tính năng" |
| Quyết định user | Bỏ thích / bỏ xem sau / xóa lịch sử: **giữ sự kiện `user_interactions` (dữ liệu train Two-Tower), chỉ ẩn/đổi trạng thái**. "Danh sách của tôi": **đầy đủ** (tạo/đổi tên/xóa, thêm/bỏ clip, xem; 50 danh sách/người, 500 clip/danh sách, tên 1–60 ký tự). |
| Contract | OpenAPI 0.13.0 (chỉ thêm path; `/api/users/me/likes` giữ shape, nguồn đổi sang trạng thái) → regenerate Go + TS (CMS = Client) trước code. Migration `008_user_library.sql` chỉ thêm bảng, backfill like/save cũ từ sự kiện. |

Acceptance:
1. Thích + Xem sau có trạng thái thật (PUT/DELETE từng clip, idempotent, 404 clip không công khai); lần đầu thích/lưu vẫn ghi 1 sự kiện `like`/`save` (role client) cho Two-Tower; bỏ thích/bỏ lưu không xóa sự kiện.
2. `GET /api/users/me/saved` (ClipPage, mới nhất trước); `GET /api/users/me/likes` từ trạng thái (bỏ thích → biến mất); trạng thái hàng loạt cho ≤50 clip để vẽ nút.
3. Lịch sử: xóa 1 clip / xóa tất cả = ẩn các lần xem trước thời điểm xóa (xem lại sau đó hiện lại); sự kiện giữ nguyên.
4. Danh sách riêng: CRUD + thêm/bỏ clip + xem nội dung (cursor); tên trùng của cùng user → 409; vượt giới hạn → 409; chỉ chủ sở hữu (khác user → 404).
5. Client: trang chủ (feed), khám phá, chi tiết video có Thích / Xem sau / Thêm vào danh sách / Chia sẻ với trạng thái thật; khám phá có chọn tốc độ phát (0.5–2×); Thư viện: 3 tab thật, sidebar "Danh sách của bạn" (tạo/đổi tên/xóa/mở), menu trên thẻ (bỏ khỏi tab/danh sách, thêm vào danh sách), xóa toàn bộ lịch sử có xác nhận.
6. Gate: Go vet/test/build + real-PG; Client tsc + lint + build; E2E thật trên stack (tài khoản QA tự tạo, manifest trước/sau, dọn sạch); Design Parity 390×844 + 1440×900 gồm loading/empty/error.
Ngoài phạm vi: chuông thông báo client (chưa có API — giữ disabled), "Phổ biến nhất" trong tìm kiếm.

### INT-62 — Thông báo clip mới qua Kafka (user 2026-11-13)

| Trường | Giá trị |
|---|---|
| Owner | CLAUDE |
| Status | [x] **DONE** (Claude 2026-11-13, VERIFIED-NOW: Go vet/test, real-PG 16/16, client tsc/lint/build, fixture 94/94, live 3/3 Kafka publish→inbox ~1.7 s, manifest trước = sau) — `coordination/claude/evidence/INT-62_2026-11-13/README.md` |
| Yêu cầu user | "hãy làm 1 luồng thông báo đơn giản qua kafka khi có event được publish gửi thông báo đến user" |
| Quyết định user | Người nhận: **theo chủ đề yêu thích** — user client có preference = danh mục của clip (`coalesce(clip.category_id, video.category_id)`); clip chưa có danh mục → mọi user client. |
| Contract | OpenAPI 0.14.0 (chỉ thêm) → regenerate Go + TS. Migration `009_user_notifications.sql` (chỉ thêm bảng). Kafka topic mới `clip.published`. |

Acceptance:
1. CMS publish clip lần đầu (draft → published) → gateway publish Kafka `clip.published` `{clip_id, video_id, published_at}` (key = clip_id). Lỗi Kafka không làm hỏng publish (log); publish lại clip đã published không phát sự kiện.
2. Consumer group `gateway-notifications` đọc sự kiện, đọc lại sự thật từ Postgres (clip còn công khai), tạo 1 thông báo/user theo quy tắc người nhận; idempotent `(user, kind, clip)` → Kafka giao lại không nhân bản.
3. API: `GET /api/users/me/notifications` (mới nhất trước, cursor, `unread_count`, chỉ clip còn công khai), `POST /api/users/me/notifications/read` (`ids` hoặc tất cả).
4. Client: chuông bật, badge số chưa đọc, dropdown, bấm mở clip + đánh dấu đã đọc, "Đánh dấu tất cả đã đọc"; poll 60 s; 390 + 1440 không tràn.
5. Gate: Go vet/test + real-PG; Client tsc/lint/build; E2E thật: publish clip qua CMS API → thông báo xuất hiện cho user QA đúng chủ đề, không cho user QA khác chủ đề; dọn dữ liệu QA, khôi phục trạng thái clip, manifest trước/sau.
Ngoài phạm vi: email/push, WebSocket/SSE (poll đủ cho "đơn giản"), thông báo CMS (đã có chuông INT-59).

### INT-63 — BUG: đăng nhập/đăng xuất ở Client làm CMS đăng nhập/đăng xuất theo và ngược lại (user 2026-11-13)

| Trường | Giá trị |
|---|---|
| Owner | CLAUDE |
| Status | [x] **DONE** (Claude 2026-11-13, VERIFIED-NOW: Go test cookie theo app, CMS fixture 9/9, live cross-app 1/1 + auth live 4/4) — `coordination/claude/evidence/INT-63_2026-11-13/README.md` |
| Yêu cầu user | "tại sao khi login hay đăng xuất ở client thì ở cms cũng login hoặc logout và ngược lại hãy rà bug này" |
| Nguyên nhân | Gateway đặt MỘT cookie `refresh` (Path=/, host-only) cho mọi app. Cookie không phân biệt cổng → `localhost:3000` (Client) và `localhost:5173` (CMS) dùng chung: login bên này ghi đè phiên bên kia, logout xóa cookie + thu hồi phiên chung. |
| Sửa | Cookie theo app: CMS gửi `X-App: cms` → cookie `cms_refresh`; Client (không header) giữ `refresh`. OpenAPI 0.14.1 (header tùy chọn, mô tả cookie). Tác dụng phụ một lần: phiên CMS hiện có phải đăng nhập lại. |

Acceptance: Go test tách cookie (login/refresh/logout/đổi mật khẩu/thu hồi phiên khác của CMS chỉ đụng `cms_refresh`); CMS + Client E2E cập nhật; live: cùng trình duyệt đăng nhập cả hai, đăng xuất CMS → Client vẫn refresh được và ngược lại; tài khoản QA tự tạo, dọn sạch.

### INT-64 — Thông báo đã đọc, danh mục AI, chuông CMS "đã xem", trình phát + "Sắp phát tiếp" trang chủ (user 2026-11-13)

| Trường | Giá trị |
|---|---|
| Owner | CLAUDE |
| Status | [x] **DONE** (Claude 2026-11-13, VERIFIED-NOW: Go + real-PG 17/17, CMS fixture 79/79, client fixture 94/94, live 2/2 với cả 2 app đăng nhập; duyệt AI 6/6 video) — `coordination/claude/evidence/INT-64_2026-11-13/README.md` |
| Yêu cầu user | "các thông báo khi đọc chưa được đánh dấu là đã đọc … ở cả client lẫn cms … khám phá theo các tag category chưa hiển thị highlight mới, đang thịnh hành, phổ biến … kiểm tra có phải đang dùng AI model gợi ý không … sắp phát tiếp hơi thô … frame video cần thêm play pause, mặc định tự động phát, hết tự chuyển reels khác, reels mặc định bật âm thanh" |
| Rà soát | (1) Client đánh dấu đọc: API + UI đúng (trình duyệt mới 4→3→0); tài khoản user bị ảnh hưởng bởi bug cookie chung INT-63 (tab Client làm mới token sang phiên admin). (2) Chuông CMS = số đếm sống, không có "đã đọc". (3) Khám phá theo danh mục: API trả `[]`; 0/4 video có clip công khai được gán danh mục — AI gợi ý đúng nhưng chưa ai duyệt. (4) Feed `popularity`, Two-Tower TẮT (D18, chờ cổng v2). (5) Feed: `loop` (không tự chuyển), `muted` mặc định, nút play ẩn khi phát, "Sắp phát tiếp" thumbnail dọc lớn và rời feed. |
| Quyết định user | Danh mục: **tự gán gợi ý AI khi xử lý xong** (cài đặt CMS, bật mặc định, admin vẫn sửa được) + nút **"Duyệt tất cả gợi ý AI"** cho video cũ (chạy cho video hiện có, manifest trước/sau). Chuông CMS: **"đã xem" = chỉ báo cái mới**, lưu theo tài khoản trên server. |

Acceptance: API 0.15.0 (chỉ thêm) + migration 010; Go/real-PG test; CMS tsc/build + fixture; Client tsc/lint/build + fixture; live: thông báo client đọc/đọc hết khi đăng nhập cả 2 app, CMS badge về 0 sau khi xem và tăng khi có cái mới, danh mục hiện trong Khám phá, feed tự phát có tiếng (hoặc fallback tắt tiếng khi trình duyệt chặn) + nút play/pause + tự chuyển reel khi hết; 390 + 1440.

### INT-65 — Rà soát giao diện Client so với Stitch: hiệu ứng + bố cục (user 2026-12-03)

| Trường | Giá trị |
|---|---|
| Owner | CLAUDE |
| Status | [x] **DONE** (Claude 2026-12-04, VERIFIED-NOW: client tsc/lint/build, fixture 104/104, chụp lại 19/19; kiểm chứng độc lập 39 sửa đủ + 2 một phần có lý do) — `coordination/claude/evidence/INT-65_2026-12-03/README.md`. Rà soát `929d873`: 175 lệch thật = 3 cao / 38 trung bình / 123 thấp + 11 có chủ đích. User 2026-12-04 duyệt sửa cao + trung bình → `e905f96`. **Còn:** 123 lệch thấp (để sau); chưa triển khai container (Docker tắt). |
| Yêu cầu user | "hãy so lại giao diện của dự án với stitch_ai_video_platform_vietnamese kiểm tra xem từ hiệu ứng, bố cục UI đã khớp chưa" |
| Phạm vi | 10 màn Stitch (Client): đăng nhập, đăng ký, quên mật khẩu, chọn sở thích, feed, khám phá, tìm kiếm đa phương thức, thư viện, chi tiết video (2 biến thể mobile) × 390×844 + 1440×900. CMS không có trong thư mục Stitch này. |

Acceptance: chụp Stitch `code.html` và Client (build HEAD, API mock fixture, không đụng dữ liệu thật) cùng viewport; so bố cục (vị trí/kích thước/khoảng cách/màu/chữ) và hiệu ứng (hover, transition, animation, trạng thái active/focus) từng màn; danh sách lệch có bằng chứng (ảnh + dòng CSS/TSX) ở `coordination/claude/evidence/INT-65_2026-12-03/`; lệch có chủ đích (API thật thiếu, CẮT-list, nội dung giả trong Stitch) ghi riêng.

### INT-66 — Lỗi trả về UI: mã lỗi cụ thể + thông báo thân thiện (user 2026-12-04)

| Trường | Giá trị |
|---|---|
| Owner | CLAUDE |
| Status | [x] **DONE** (Claude 2026-12-07, VERIFIED-NOW) — code + fixture `a94cb11` + `ed491ac`; triển khai trong `int68-b405c01` (gateway/cms) + `int68-6863fe4` (client); live `e2e/int66_wrong_password_live.spec.ts` 4/4 (CMS + Client × 390/1440: `INVALID_CREDENTIALS` → "Email hoặc mật khẩu không đúng", không lộ text server) — ảnh `evidence/INT-66_2026-12-04/live/`. |
| Yêu cầu user | "các lỗi trả ra cho UI cần được tạo đúng ví dụ mật khẩu không đúng hoặc thông báo lỗi vvv không trả lỗi server hãy trả mã lỗi và chuyển lỗi sang thân thiện với người dùng" (ảnh: CMS login sai mật khẩu hiện "Missing or invalid access token") |
| Nguyên nhân | Login sai mật khẩu trả `UNAUTHORIZED` + message tiếng Anh giống lỗi thiếu token (`auth/service.go:58-61`); CMS `errorMessage` (`cms/src/lib/apiClient.ts:6`) và Client (`client/src/lib`) hiện nguyên `error.message` của server; nhiều tình huống khác nhau dùng chung `CONFLICT`/`INTERNAL`. |
| Contract | OpenAPI 0.16.0 (chỉ thêm mã; HTTP status giữ nguyên): danh mục mã lỗi trong schema `Error`; mã cụ thể mới cho tình huống người dùng gặp (đăng nhập sai, token khôi phục sai/hết hạn, phiên hết hạn, các xung đột CONFLICT phân biệt). Regenerate types (CMS = Client). |

Acceptance:
1. Backend trả mã lỗi cụ thể, ổn định; `message` chỉ để log/dev (tiếng Anh), không lộ chi tiết nội bộ (lỗi DB/stack) ra client; Go vet/test + test mã lỗi mới.
2. CMS + Client: một bảng mã → câu tiếng Việt thân thiện, dự phòng theo HTTP status/mạng; **không hiển thị `message` server** ở bất kỳ toast/ErrorState/form nào; câu theo ngữ cảnh khi cần (đăng nhập sai → "Email hoặc mật khẩu không đúng").
3. Gate: CMS tsc/build + fixture; Client tsc/lint/build + fixture; live: đăng nhập sai mật khẩu ở CMS và Client hiện câu thân thiện; 390 + 1440 không vỡ.
Ngoài phạm vi: log chẩn đoán dành cho admin (chi tiết lỗi job xử lý trong CMS Hàng đợi) vẫn hiện nguyên văn vì là công cụ vận hành.

### INT-67 — Tóm tắt theo thể loại: mốc sự kiện bóng đá/thể thao + điểm tin cho tin tức (user 2026-12-04)

| Trường | Giá trị |
|---|---|
| Owner | CLAUDE |
| Status | [x] **DONE** (Claude 2026-12-09, VERIFIED-NOW) — live trên video QA riêng (user chọn): `e2e/int67_summary_live.spec.ts` 3/3 — bóng đá: nháp chưa xác nhận, công khai rỗng trước duyệt, duyệt sớm 422 MOMENTS_UNCONFIRMED, CMS chọn nhãn → tóm tắt dựng lại → duyệt → API công khai + Client đúng (không lộ gợi ý/xác nhận); tin tức: "Điểm tin" + cảnh báo → duyệt; xóa QA 204, preservation PASS. Ghi nhận chất lượng: trích lời bình ASR nhiễu ("CỦA TẬT"), dòng điểm tin MiniGPT bịa tên/địa danh, mỗi lần chạy khác — biên tập viên là chốt chặn. Trước đó: DEFERRED (2026-12-07) — user "1 không": không kiểm live trên dữ liệu thật (không tạo lại bản nháp video có sẵn, không duyệt ra công khai); mở lại khi user yêu cầu. Trước đó: BLOCKED chờ user duyệt phạm vi live — code xong `afb3fd0` + `202b9a3` (VERIFIED-NOW: Go vet/test/build, CMS fixture 91/91, Client fixture 110/110; review cuối không còn HIGH). Real-Mongo PASS + đã triển khai (gateway/cms `int68-b405c01`, client `int68-6863fe4`) 2026-12-07. **Còn:** kiểm live = tạo lại bản nháp cho video có sẵn + duyệt 1 video ra công khai (đổi dữ liệu thật) — chờ user cho phép — `coordination/claude/evidence/INT-67_2026-12-04/README.md` |
| Yêu cầu user | "tóm tắt ngắn chỉ cần ghi nội dung ví dụ như với nội dung highlight cần tổng hợp tình huống nguy hiểm, bàn thắng phút bao nhiêu, với tin tức thì điểm qua tin chính" → user duyệt đề xuất: hướng 1 (mốc sự kiện từ highlight + lời bình, không train) cho bóng đá/thể thao + hướng 2 (điểm tin: MiniGPT tóm từng mẩu tin) cho tin tức. |
| Quyết định user 2026-12-04 (sau 2 vòng review: bắt từ khóa trên ASR vẫn gắn nhãn sai) | **Bóng đá: AI gợi ý nhãn, admin xác nhận** — mỗi mốc có nhãn gợi ý (chưa xác nhận); CMS cho chọn nhãn đúng/bỏ mốc; duyệt bị chặn nếu còn mốc chưa xác nhận; câu tổng kết do server dựng lại từ mốc đã xác nhận (không đếm mốc đã bỏ). **Tin tức: giữ điểm tin MiniGPT + bộ lọc số/chiều tăng giảm**, CMS cảnh báo "Kiểm tra lại số liệu trước khi duyệt" và cho bỏ từng dòng; câu điểm tin dựng lại từ dòng còn lại. |
| Hiện trạng | MiniGPT `8a62e953` chỉ sinh 1 đoạn sapo; `key_moments` có trong schema nhưng không nơi nào ghi; 8/8 video tóm tắt trống vì cổng chất lượng transcript (ASR bóng đá CER ~73%). Không có model nhận dạng sự kiện; highlight model chỉ chấm điểm theo giây. |

Acceptance:
1. Hàm thuần (domain) dựng tóm tắt theo thể loại video (danh mục đã gán, dự phòng gợi ý ViT): **bóng đá/thể thao** = mốc từ `ai_generated_clips` (top điểm, xếp theo thời gian) + nhãn sự kiện theo từ khóa lời bình quanh mốc (bàn thắng / cứu thua / phạt đền / thẻ phạt / tình huống nguy hiểm / mặc định "Tình huống nổi bật") + "phút X" chỉ khi lời bình nói rõ; trích lời bình chỉ khi đoạn đủ tin cậy; tóm tắt 1–2 dòng chỉ nội dung (số bàn thắng/tình huống + mốc); không cần cổng transcript vì mốc lấy từ highlight. **Tin tức** = chia lời thoại thành mẩu tin, MiniGPT tóm mỗi mẩu 1 dòng (≤5), bỏ mẩu không đạt cổng chất lượng. **Khác** = đoạn MiniGPT như cũ + mốc highlight. Không bịa: không suy ra phút trận từ thời điểm video, không đặt nhãn sự kiện khi không có từ khóa.
2. Lưu `summary` (draft) + `key_moments`; pipeline xử lý và nút "Tạo lại tóm tắt" CMS dùng cùng logic; API public chỉ trả `key_moments` khi tóm tắt đã duyệt (như `summary`). OpenAPI 0.17.0 (chỉ thêm/ghi rõ hành vi) + regenerate types.
3. CMS hiển thị mốc trong khung biên tập tóm tắt trước khi duyệt; Client hiện tóm tắt nhiều dòng + mốc như Stitch.
4. Gate: Go vet/test (bảng test cho từng thể loại, phút, từ khóa, transcript nhiễu, không clip) + real-PG/Mongo nếu đổi repo; CMS tsc/build + fixture; Client tsc/lint/build + fixture; live: tạo bản nháp cho video hiện có (manifest trước/sau), chỉ hiện công khai sau duyệt.

### INT-68 — Trợ lý AI phía Client: tìm video + tạo highlight từ video user tải lên (user 2026-12-07)

| Trường | Giá trị |
|---|---|
| Owner | CLAUDE |
| Status | [x] **DONE** (Claude 2026-12-07, VERIFIED-NOW) — backend/API 0.18.0 `908d3e0`, Client `3ec3670`, real-PG test `b405c01`, fix `6863fe4`. Go vet/test + real-PG/Mongo PASS; fixture 5/5 + cũ 110; migration 011 lên DB; triển khai `int68-b405c01`/`int68-6863fe4` (env hash không đổi); live 3/3: video V.League 5 phút 89 MB tải thẳng MinIO → highlight phát được, user khác 404, không lộ search/list, xóa sạch MinIO/Mongo; preservation: dữ liệu gốc giữ nguyên. Hạn chế: highlight dài theo đề xuất model (video thử: 1 đoạn 7 s) — hướng cải thiện chờ user. `coordination/claude/evidence/INT-68_2026-12-07/README.md` |
| Yêu cầu user | "tạo thêm tính năng chatbot AI ở phía client" → chọn "trợ lý tìm video và tạo video highlight cho riêng user"; "luồng tạo video hightlight phía client user là user tải video trong chat bot và chat bot xử lý sau đó trả lại video highlight cho user"; "hãy bắt đầu thực hiện" (đồng ý mặc định: ≤500 MB, ≤30 phút, 3 video/ngày/user, tự xóa sau 7 ngày, highlight ≤3 phút). Không train model mới; CMS không đổi UI. |
| Thiết kế | **Tải lên:** trình duyệt POST thẳng MinIO bằng presigned POST policy (`content-length-range` ≤500 MB) — không qua proxy Next (proxy giữ cả body trong RAM, mặc định cắt 10 MB). Gateway cấp policy → user tải → `start` kiểm Stat (tồn tại, ≤500 MB) rồi tạo job + `video.uploaded`. **Riêng tư:** `videos.visibility` public/private; private: bỏ index Milvus/thumbnail, bỏ ASR + tóm tắt + gợi ý danh mục; lọc private khỏi `/api/videos`, `/api/videos/{id}*`, `/api/search`, interactions, CMS (video/clip/job/overview/alert), product export; CMS không publish được clip của video private. **Ghép:** job xong → top đoạn AI theo điểm tới ≤180 s → `CompilationSegments` → clip draft (owner) → `clip.cut.requested` (worker cắt có sẵn). Trạng thái highlight suy ra lúc đọc từ job + clip. **Giới hạn:** 3/24 h/user (429), hàng chờ private toàn hệ thống ≤5 (429), >30 phút → lỗi `VIDEO_TOO_LONG`; dọn sau 7 ngày (goroutine gateway) + user tự xóa. **Trợ lý tìm:** phân tích câu tiếng Việt bằng luật phía Client → `/api/search` (từ khóa) hoặc `/api/videos` (danh mục + mới nhất/xu hướng); không endpoint mới. |
| Contract | OpenAPI 0.18.0: thêm `/api/users/me/highlights` (GET list, POST tạo + policy), `/{id}` (GET, DELETE), `/{id}/start` (POST); mã lỗi mới; regenerate types. Migration 011 (`videos.visibility`, bảng `user_highlights`). |
| Giới hạn đã biết | Model highlight chỉ train bóng đá (tốt) + tin tức (yếu, AI-32/33) — thể loại khác kết quả thất thường, chat ghi rõ. Pipeline FIFO 1 luồng: job private xếp chung với CMS (giới hạn hàng chờ ≤5 thay cho ưu tiên). |

Acceptance:
1. Backend: route user + migration + lọc riêng tư ở mọi chỗ liệt kê; test Go (domain: chọn đoạn ≤180 s, suy trạng thái, quota; handler: quota/hàng chờ/sở hữu — user khác 404; leak: video private không ra list/search/CMS); Go vet/test/build; real-PG test cho migration + query lọc.
2. Client: trang Trợ lý (chat) — tìm video theo câu; đính kèm video → tiến độ tải → trạng thái xử lý → phát + tải highlight; trang "Highlight của tôi" (xem/xóa). Thông báo lỗi theo mã (INT-66). tsc/lint/build + fixture; 390 + 1440.
3. Live: stack thật, 1 video bóng đá tải lên → highlight MP4 phát được; user khác không thấy; video không xuất hiện ở feed/search/CMS; xóa → MinIO + DB sạch. Manifest trước/sau.

### INT-69 — Highlight cá nhân quá ngắn: lấp thêm theo điểm từng giây (user 2026-12-07)

| Trường | Giá trị |
|---|---|
| Owner | CLAUDE |
| Status | [x] **DONE** (Claude 2026-12-08, VERIFIED-NOW) — `efb1afb` + deploy gateway `int69-efb1afb`; Go vet/test PASS; live 3/3 sau reboot: video V.League 5 phút → highlight 63 s (trước 7 s), phát được, riêng tư, xóa sạch; preservation PASS — `coordination/claude/evidence/INT-69_2026-12-08/README.md` |
| Yêu cầu user | Sau live INT-68 (video V.League 5 phút → model chỉ đề xuất 1 đoạn 7 s → highlight 7 s), Claude đề xuất "tự lấp thêm các giây có điểm cao nhất cho tới khoảng 60 giây (không cần train lại)" → user "2 duyệt". |
| Thiết kế | Sau khi chọn đoạn AI (≤180 s): nếu có ≥ 1 đề xuất AI và tổng < 60 s → thêm cửa sổ 10 s quanh các giây điểm cao nhất (timeline_scores > 0) chưa nằm trong đoạn đã chọn, gộp chồng lấn, tới khi ≥ 60 s hoặc hết giây. Không có đề xuất AI → vẫn `NO_AI_HIGHLIGHTS` (không bịa). Không đổi model/ngưỡng; CMS không đổi. |
| Contract | OpenAPI 0.18.1: chỉ ghi rõ hành vi trong mô tả (không đổi field/path/status). |

Acceptance: hàm thuần + bảng test (đủ 60 s thì giữ nguyên; lấp đúng thứ tự điểm; không trùng giây đã có; kẹp [0, duration]; video ngắn hơn 60 s; không đề xuất → không lấp); Go vet/test; triển khai gateway; live lại video V.League → highlight ≥ 60 s phát được; dọn dữ liệu QA + preservation.

### INT-70 — Nâng cấp Next.js (Client) theo cảnh báo lỗ hổng bảo mật (user 2026-12-07)

| Trường | Giá trị |
|---|---|
| Owner | CLAUDE |
| Status | [x] **DONE** (Claude 2026-12-08, VERIFIED-NOW) — `64c67dc` next/eslint-config-next 16.5.1; prod audit 0; tsc/lint/build exit 0; fixture 115/20 skip; image `video-ai-client:int70-64c67dc` (npm ci trong Linux) đã deploy, env hash không đổi; smoke live 4/4 + 5/5. Dev-only cross-spawn/minimatch có từ trước — ngoài phạm vi. `coordination/claude/evidence/INT-70_2026-12-08/README.md` |
| Advisory (npm audit 2026-12-08) | `next` 16.0.0–16.4.4: 6 lỗ hổng moderate — GHSA-mfr8-8qww-v76h, GHSA-vc7v-qv4w-wrv8 (cache `use cache`/root params), GHSA-7qx7-33qx-rqx2 (SVG image optimizer), GHSA-f3mh-rxg3-f5g2 (HttpOnly cookie, Edge runtime), GHSA-pc58-hwjq-p385 (response injection self-hosted), GHSA-rhh4-g77r-r9qj (cache binary args). Bản vá: **16.5.1** (không phải major). |
| Yêu cầu user | "3 tạo task riêng" — `next build` (Next 16.4.3) dưới agent dừng với SecurityFatalError: "Your version of Next.js is affected by a known security vulnerability", gợi ý `next upgrade --agent=security`. |

Acceptance: xác định advisory cụ thể + bản vá nhỏ nhất (npm advisory/Next changelog); nâng `next` (+ `eslint-config-next` nếu cần) trên nhánh/worktree riêng; lockfile mới → image Client build lại từ `client/Dockerfile` (không overlay được vì đổi node_modules; kiểm dung lượng C: trước); Client tsc/lint/build + fixture (assistant 5 + cũ 110) + live smoke; không đổi hành vi.

### INT-71 — Nạp video thật để thu tương tác người dùng thật (gợi ý cá nhân) (user 2026-12-09)

| Trường | Giá trị |
|---|---|
| Owner | CLAUDE |
| Status | [x] **DONE** (Claude 2026-12-09, VERIFIED-NOW) — 40/40 video xử lý + danh mục + ghi nguồn, 40 clip publish (13 highlight AI, 27 60 s đầu); gateway `int71-ae6c1c8` + `PRODUCT_DATA_ORIGIN=product`, backfill training_origin (không còn unknown); `check_interactions.sh` export thật → 158 tương tác hợp lệ, gate TRAIN_EXPERIMENTAL; preservation PASS (5 699 vector ma của video đã xóa được Milvus dọn). Tiếp: AI-12 train thử khi đủ user thật; INT-03 cờ thử nghiệm. `coordination/claude/evidence/INT-71_2026-12-09/README.md` |
| Yêu cầu user | "Dữ liệu tương tác thật bạn hãy đẩy lên dần các video thật, publish lên để kiểm tra tính năng gợi ý theo người dùng" → chọn: tương tác do bạn + người thật dùng Client (không sinh tương tác giả vào DB sản phẩm); trộn bộ video có sẵn trên D:; Client hiển thị gợi ý cá nhân bằng cờ thử nghiệm (mặc định tắt) khi chưa qua PRODUCTION_READY. |
| Phạm vi | 40 video thật (0,89 GB): Tin tức 22, Giáo dục 6, Bóng đá 4, Công nghệ 3, Du lịch 3, Giải trí 2. CC BY / CC BY-SA ghi công trong mô tả; 2 đoạn V.League 5 phút bản quyền VPF ghi "chỉ thử nghiệm nội bộ". Loại bộ test cố định `highlight_news_test_v1`. Không duyệt tóm tắt AI (để biên tập viên). Đợt 10 video, chỉ chạy khi hàng chờ rỗng và C: ≥ 3 GB. |
| Tiếp theo | Người thật dùng Client → AI-12: export bundle, `TRAIN_EXPERIMENTAL` (sandbox) so với Popularity → INT-03 chế độ thử nghiệm có cờ (OpenAPI + CMS Settings + feed, nhãn "Thử nghiệm"). |

Acceptance: manifest + state (video id từng mục) commit; mọi video `processed`, đúng danh mục, mô tả ghi nguồn/giấy phép, hiện trên Client; preservation: dữ liệu gốc không đổi, chỉ thêm đúng các video đã nạp.

### INT-72 — Phụ đề máy nháy quá nhanh + mốc tóm tắt trích chữ ASR rác + ẩn phụ đề kém ở Client (user 2026-12-14)

| Trường | Giá trị |
|---|---|
| Owner | CLAUDE |
| Status | [x] **DONE** (Claude 2026-12-14, VERIFIED-NOW) — code `0aed273`, gateway + client `int72-0aed273`; live: 98 → 64 cues, median 0,96 → 2,22 s, mốc không trích chữ ASR, Client ẩn phụ đề quality < 0,7. Bằng chứng `coordination/claude/evidence/INT-72_2026-12-14/README.md` |
| Yêu cầu user | Sau thử video mới (AI-34): "lồng tiếng phụ đề bị nhanh quá so với video và phụ đề AI bị "ÍN RƯN ĐỘN CỨI…" như thế này tóm tắt không rõ chữ" → chọn "Làm cả 2" + "Ẩn đến khi biên tập". |
| Chẩn đoán | Video `vid_dnk3n732jq6c`: 98 dòng, trung vị 0,96 s, 34 dòng < 0,6 s, phụ đề chỉ hiện 136/300 s (ASR cắt ở mọi khoảng lặng 200 ms, kết thúc dòng ở ký tự cuối). Mốc nổi bật bóng đá trích "CÀ SỬ THỦA HÀN RẦN": từng từ là âm tiết thật nên qua lọc `trusted()` dù cả bài quality 0,665. |
| Phạm vi | (1) gateway: ghép mẩu ASR cách < 1 s thành dòng ≤ 80 ký tự / ≤ 7 s, mỗi dòng hiện ≥ max(1,5 s, ký tự/15) không đè dòng sau — chỉ phụ đề máy mới lưu; (2) digest bóng đá: cả bài không đạt `Summarizable` → mốc chỉ theo clip, không trích chữ ASR; (3) Client: phụ đề có transcript_quality < 0,7 ẩn (overlay + bản ghi), hiện khi biên tập viên sửa trong CMS và quality ≥ 0,7. CMS giữ nguyên (biên tập vẫn thấy). Video cũ không xử lý lại. |

Acceptance: Go vet/test + Client tsc/lint/build + fixture e2e liên quan PASS; deploy gateway + client; kiểm live bằng 1 lần tải lại video thử (CLAUDE-QA): dòng ngắn nhất ≥ 1,5 s hoặc bị chặn bởi dòng sau, mốc không trích chữ khi quality < 0,7, Client không hiện phụ đề, CMS vẫn hiện.

### INT-73 — TL;DR trích câu cho video bóng đá không có pha bóng + bỏ đoạn phụ đề chỉ có chữ cái lẻ (user 2026-12-21)

| Trường | Giá trị |
|---|---|
| Owner | CLAUDE |
| Status | [x] **DONE** (Claude 2026-12-21, VERIFIED-NOW) — code `5979cff` + `5a030dc`, gateway `int73-5a030dc`; live: `vid_dnq8w1zbldiw` có tóm tắt 4 câu trích, 0 mốc, `summary_matches_moments` null. Lọc chữ cái lẻ chỉ áp cho video tải mới. Bằng chứng `coordination/claude/evidence/INT-73_2026-12-21/README.md` |
| Yêu cầu user | Sau thử ASR v6 (AI-42): "phần Tóm tắt AI (TL;DR) cũng chưa tạo được" → chọn "Trích câu từ phụ đề (Recommended)"; video highlight bình luận tiếng Anh ra dòng "N", "T", "Đ" 92–99 % tin cậy: "đa phần tiếng anh sẽ bị như thế này". |
| Chẩn đoán | `vid_dnq8w1zbldiw` (phân tích trước trận, quality 0,855): thể loại Bóng đá → `matchDigest` tóm tắt "" tới khi biên tập xác nhận mốc; 0 clip nổi bật → 0 mốc → không bao giờ có tóm tắt. MiniGPT thử 3 lần trên transcript này bịa "Thái Lan", "U23", "Nigeria" → không dùng MiniGPT. `vid_dnq956dfubda`: 14 dòng 1,5 s chỉ chữ cái lẻ — ASR chỉ tiếng Việt nhặt vài ký tự trên tiếng Anh/tiếng ồn; confidence tính cả khung blank nên cao. |
| Phạm vi | (1) `SpokenSegments`: bỏ dòng mà mọi từ ≤ 1 chữ cái (chỉ phụ đề máy mới lưu; video cũ không xử lý lại). (2) `matchDigest` không có clip nổi bật + cả bài `Summarizable` → tóm tắt nháp = tối đa 4 dòng phụ đề tin cậy (`trusted`, ≥ 8 từ), mỗi phần tư thời lượng một dòng dài nhất, theo thứ tự video, "Trích phụ đề:\n• …"; không mốc; `summary_matches_moments` = null khi bóng đá không có mốc (không cảnh báo "đã sửa tay"). Không đổi OpenAPI. |

Acceptance: Go vet/test/build; deploy gateway (overlay); live: tạo lại bản nháp AI cho `vid_dnq8w1zbldiw` qua API CMS → tóm tắt trích câu, không mốc.

## Các gate riêng / việc phụ thuộc

| Check | Task | Status | Dependency / giới hạn |
|---|---|---|---|
| [ ] | INT-03 | BLOCKED | Personalizedrecommendation chờ AI-12/dữliệu sản phẩm/qualitygateD19/API; hiệnMVPpopularity đang hoạt động. Không tạo vector/metadata giả. |
| [ ] | INT-07 | BLOCKED | Load50video theo tiêu chí phần cứng/GPU/VRAM AI-04; CPU exploratory không thay nghiệm thu GPU. |
| [ ] | INT-08 | BLOCKED | Soak48h, phụ thuộc INT-07. |
| [ ] | INT-09 | TODO | Docs bàn giao/số liệu hệ thống, phụ thuộc INT-05…08. Có thể chuẩn bị nội dung ổn định nhưng chưa chốt số liệu chưa đo. |
| [ ] | INT-10 | DEFERRED / OUT_OF_SCOPE | Client forgot/reset ngoài scope; CMS đã bỏ trongINT-47. Không xóa/revert/mở rộng Client recovery nếu chưa có scope mới. |

## REVIEW cần đối chiếu để đóng tracker, không mặc định phải viết thêm code

| Check | Task | Nội dung / hướng đối chiếu |
|---|---|---|
| [x] | INT-00 | DONE (Claude 2026-11-03, REVIEW đối chiếu — `coordination/claude/evidence/REVIEW_2026-11-03/README.md`). Hạ tầng/dependency/mock khởi tạo; so bằng chứng cleanimage/worker và các actual runtime releases đã có. |
| [x] | INT-01 | DONE (Claude 2026-11-03, REVIEW đối chiếu — `coordination/claude/evidence/REVIEW_2026-11-03/README.md`). Backend trên stack thật; đã có actualE2E, đối chiếu acceptance và release hiện tại. |
| [x] | INT-02 | DONE (Claude 2026-11-03, REVIEW đối chiếu — `coordination/claude/evidence/REVIEW_2026-11-03/README.md`). Persistence Postgres nghiệp vụ; đối chiếu adapter/restart và live chứng cứ, không quay lại memory. |
| [x] | INT-11 | DONE (Claude 2026-11-03, REVIEW đối chiếu — `coordination/claude/evidence/REVIEW_2026-11-03/README.md`). HTTP media Docker↔AI; mô tả host cũ là lịch sử, runtime hiện officialcontainer/v3 đã kiểm. |
| [x] | INT-12 | DONE (Claude 2026-11-03, REVIEW đối chiếu — `coordination/claude/evidence/REVIEW_2026-11-03/README.md`). CMS accessJWT-in-RAM/refresh; đối chiếu security convention và tests đã có. |
| [x] | INT-13 | DONE (Claude 2026-11-03, REVIEW đối chiếu — `coordination/claude/evidence/REVIEW_2026-11-03/README.md`). Ingest image/clean build; deployedworker và pipeline đã chạy, xem còn acceptance clean-machine nào thật sự thiếu. |
| [x] | INT-15 | DONE (Claude 2026-11-03, REVIEW đối chiếu — `coordination/claude/evidence/REVIEW_2026-11-03/README.md`). Interaction/export choTwoTower; schema/provenance accepted khác với dataquality gate. Cập nhật NO_DATA cũ bằng snapshot hợp lệ trước quyết định tiếp. |
| [x] | INT-16 | DONE (Claude 2026-11-03, REVIEW đối chiếu — `coordination/claude/evidence/REVIEW_2026-11-03/README.md`). Same-origin Client API transport; đối chiếu deployedimage/liveauth evidence. |
| [x] | INT-17 | DONE (Claude 2026-11-03, REVIEW đối chiếu — `coordination/claude/evidence/REVIEW_2026-11-03/README.md`). Client framework migration; đối chiếu build/lint/audit/runtime evidence và acceptance, không tự nâng framework lại. |
| [x] | INT-18 | DONE (Claude 2026-11-03, REVIEW đối chiếu — `coordination/claude/evidence/REVIEW_2026-11-03/README.md`). Bounded dependency startup; cold-start thật đã có ởINT-27, đối chiếu đủ acceptance trước đóng. |
| [x] | INT-19 | DONE (Claude 2026-11-03, REVIEW đối chiếu — `coordination/claude/evidence/REVIEW_2026-11-03/README.md`). Cursor/error contract; kiểm provenance schema/generatedtypes và pagination evidence, không mở endpoint mới. |
| [x] | INT-20 | DONE (Claude 2026-11-03, REVIEW đối chiếu — `coordination/claude/evidence/REVIEW_2026-11-03/README.md`). CMS metadata contract; đã có public0.4…0.8, đối chiếu release/schema evidence. |
| [x] | INT-21 | DONE (Claude 2026-11-03, REVIEW đối chiếu — `coordination/claude/evidence/REVIEW_2026-11-03/README.md`). Approved CMSplanA persistence/mapping;006/004 và deploy liên quan đã có, final UI/live acceptance phải nêu rõ scope. |
| [x] | INT-24 | DONE (Claude 2026-11-03, REVIEW đối chiếu — `coordination/claude/evidence/REVIEW_2026-11-03/README.md`). Draftsubtitle/summaryapproval; actual source/deployedproof đã có, đối chiếu full acceptance và liên kếtINT-26/50/57. |
| [x] | INT-29 | DONE (Claude 2026-11-03, REVIEW đối chiếu — `coordination/claude/evidence/REVIEW_2026-11-03/README.md`). Unified deletion contract; generatedschema và actual repeateddelete/backend cleanup đã có, đối chiếu trước đóng. |

INT-38 ở nhóm giao diện phía trên là task REVIEW thứ16. Các ghi chú “chờ release user”, “Docker chưa lên”, “áp006”, “deploycancel”, “PID3392 đang chạy” trong checkpoint cũ không phải chỉ dẫn hiện tại: runtime đã được cập nhật, PID cũ không được tự dừng hoặc giả định còn thuộc QA. Luôn xác minh PID/port/command trước thao tác.

Thứ tự thực thi sau ACK HO-05 (HC-19 đã publish): batchINT-50/41…44/47/49 → INT-05/38 và INT-06/04/14 → đóngREVIEW có đủ chứng cứ → các gateAI/GPU/soak/docs. Không coi buildPASS hoặc backendE2E riêng củaHC-19 là fullCMSDONE.
