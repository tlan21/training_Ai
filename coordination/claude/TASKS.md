# TASKS — làn Claude (AI) · branch `claude/ai-core`

Owner duy nhất: Claude. Codex chỉ đọc (`git show claude/ai-core:coordination/claude/TASKS.md`).
Định dạng + trạng thái: `coordination/README.md` mục 4. Kiểm kê gốc: `coordination/INVENTORY_2026-10-26.md`.

## Từ 2026-11-02: Claude làm toàn bộ dự án (HO-05 / D28)
Backlog ứng dụng 32 ID INT: `coordination/claude/OPEN_TASKS.md` (tick + evidence ở đó). Bảng dưới = việc AI. Tối đa 1 IN_PROGRESS trên cả hai.

## Tổng quan

| ID | T gốc | Tên | Status | Depends on |
|---|---|---|---|---|
| AI-00 | — | Thiết lập tách làn + kiểm kê | DONE | — |
| AI-06 | T1.8 | **Ưu tiên 1** — Xác minh nguồn checkpoint + thang sẵn sàng 6 model | DONE (2026-10-26) | — |
| AI-01 | T1.8 | Phát hành AI API Contract v1 (API_READY) | DONE (2026-10-26, release #2 — hiệu lực khi lên master; recommendation DRAFT) | AI-06 |
| AI-10 | T1.8 | Health/degraded đúng ngữ nghĩa + dependency status + tự phục hồi (D15) | DONE (2026-10-26) | — |
| AI-07 | T1.8 | Vận hành runtime :8001 thật cho Codex gọi HTTP (+ sửa UTF-8 Windows) | DONE (2026-10-26; :8001 UP; ingest path ⇐ HC-05) | AI-10; Milvus stack Codex (UP) |
| AI-11 | T1.8 / T4.2 | HO-01: `video_id` tùy chọn cho Vision + index frame từ data URI 1 fps (contract minor) | DONE (2026-10-26) | HO-01 (Codex chọn HTTP media) |
| AI-13 | T1.7 / T1.8 | D18: recommendation inference không trả metadata giả + `recommendation_mode` | DONE (2026-10-26; release #3) | D18 |
| AI-14 | T1.8 | D24 bước 1: tách facade/worker trong inference-service (contract v1.3 không đổi) + worker từ xa (MODEL_WORKER_URL) + kernel Kaggle worker GPU | DONE (2026-10-30, release #5) | D24 (user 2026-10-29) |
| AI-15 | T1.8 | D24 bước 2: AI-API v2.0 (DRAFT) — AI trả vector/kết quả, Backend sở hữu MinIO/Milvus; v1.3 chạy song song; HC cho Codex | DONE (release #6, 2026-11-02) — v2.0 API_READY, v1.5 4 path /v1 DEPRECATED; bước 3 gỡ minio/pymilvus ⇐ RE:HC-17 | AI-14; Codex (HC) cho phần backend |
| AI-16 | T1.5 / T1.8 | Highlight: (B) đối chiếu checkpoint active với vòng đạt DoD; (A) hậu xử lý đúng như lúc chấm (làm mượt k, τ); (C) luật clip (độ dài, nối, biên câu) | DONE (2026-10-30, release #5) | user 2026-10-29 |
| AI-17 | T1.5 | Fusion vòng 6: chuẩn hóa theo từng video + augment chống overfit; thay vòng 5 chỉ khi val ≥ 0.2750 và gap train−val < 0.205 | DONE (release #5; thay bởi vòng 7/8) | AI-16; user 2026-10-29 |
| AI-18 | T1.5 | Fusion vòng 7: giảm overfit bằng lr/weight decay/lịch ngắn; thay vòng 6 chỉ khi val ≥ 0.3053, gap < 0.1692, val loss < 1.2136 | DONE (release #5; thay bởi vòng 8 ×10) | AI-17 |
| AI-19 | T1.5 | (a) SỬA lỗi đặc trưng vision cho highlight (serve ViT ≠ train Siamese backbone); (b) dữ liệu tin tức 10 video gốc: feature + đề xuất + trang gán nhãn người → vòng 8 | DONE (2026-10-30; fix vision + nhãn tin tức đã intake) | user 2026-10-29 |
| AI-20 | T1.5 | Fusion vòng 8: bóng đá + tin tức (nhãn người), lặp tin tức ×1/×10/×30; thay vòng 7 chỉ khi val tin tức +0.05 và giữ bóng đá | DONE (2026-10-30; quy tắc → GIỮ vòng 7; ×10 hứa hẹn, cần dữ liệu tin tức độc lập) | AI-19 |
| AI-21 | T1.5 | Xác nhận vòng 8 ×10 trên test tin tức độc lập (kênh mới, nhãn mù); đổi khi test tin tức +0.05 và bóng đá ≥ −0.01 | DONE (2026-10-30, release #5; ×10 ACTIVE) | AI-20; user 2026-10-30 (hướng 1) |
| AI-22 | T1.8 | HO-04: runtime AI chính thức = container Docker (user 2026-11-02) — image bất biến từ source hiện hành (v1.4 + AI-19 + recipe) + bằng chứng readiness/parity checkpoint–source; Codex đổi tag compose (HC-16) | DONE (2026-11-02; Codex triển khai `ai-v1.4-62b7e05` = RE:HC-16; image release #6 ⇐ HC-18) | HO-04; Docker engine UP |
| AI-23 | T1.8 | D24 bước 3: gỡ 4 path `/v1` deprecated + MinIO/Milvus khỏi inference-service (AI-API v3.0), image mới + parity | DONE (release #7, 2026-11-02); Codex đã triển khai (RE:HC-19, INT-57) | AI-15; RE:HC-17 (Codex INT-55: không còn gọi) |
| AI-24 | T1.6 | D29-A: MiniGPT thích nghi bóng đá — tiếp tục từ `cf9cfa71` trên bài báo Thể thao/bóng đá (Binhvq, nhãn biên tập báo) + replay tin chung, staged clean→ASR-noise; cổng đăng ký trước bên dưới | DONE (2026-11-05) — v2 cổng PASS 12/12, user "Thay ngay": minigpt active `8a62e953…` (AI-API v3.1), parity 3/3; human ≥3/5 vẫn mở | D29 (user 2026-11-03) |
| AI-25 | T1.4 | D29-B: ASR bóng đá — Claude tìm video bình luận bóng đá tiếng Việt giấy phép mở (CC BY/BY-SA), gửi danh sách user duyệt trước khi tải; phụ đề người sửa trong CMS → HUMAN_VERIFIED → fine-tune có guard | DONE (2026-11-05) — football replay v1 cổng 3/3, user "Thay ngay": asr active `7c497d43…` (AI-API v3.2), parity 44/44; đợt nhãn tiếp (75 đoạn v1 + 119 đoạn v2) cho vòng sau | D29; user duyệt nguồn |
| AI-26 | T1.4 | ASR giải mã beam search + từ điển âm tiết + n-gram tự train trên văn bản công khai (không đổi checkpoint); đổi cổng chất lượng phụ đề sang độ tin cậy | REVIEW (2026-11-05) — dev: CER 69,4→66,9% nhưng WER tăng; KHÔNG chạy test, không triển khai (ASR âm học quá yếu); `evidence/AI-26_2026-11-05/` | user 2026-11-05 "Từ điển + mô hình ngôn ngữ" |
| AI-27 | T1.4 | ASR mở rộng dữ liệu công khai lời chép người làm: FOSD (CC BY 4.0, ~30 h) + Common Voice 19 vi (CC0); từ ASR active `7c497d43` | DONE (2026-11-06) — cổng sửa: mục 1 PASS, test bóng đá FAIL (CER 73,56→73,73%, WER 106→114%), VIVOS/FLEURS tốt hơn → KHÔNG thay ASR | user 2026-11-05 "FOSD + Common Voice" |
| AI-28 | T1.4 | Phụ đề creator (thủ công) trên video bóng đá CC, user duyệt mẫu theo kênh → dữ liệu ASR bóng đá nhanh hơn chép tay | DONE (2026-11-06) — guard đạt (bước 900) nhưng test bóng đá FAIL (CER 73,56→73,32%, WER 106→116%); VIVOS/FLEURS tốt hơn → KHÔNG thay ASR | user 2026-11-06 "Làm" |
| AI-29 | T1.4 | ASR lớn hơn (384×12, 25,6M) train TỪ ĐẦU trên toàn bộ dữ liệu hợp lệ (~50 h); phiên thử 1 (12k bước) trước | DONE (2026-11-11, không promote; lần chấm cuối AI-30 FAIL) — 2 phiên 24k bước: VIVOS/FLEURS test tốt hơn nhiều (FLEURS CER 34→20,5%) nhưng bóng đá FAIL (73,6→78,4%, 5 đoạn bịa chữ trên nhạc/tiếng sân); phiên 3 "dạy im lặng": bóng đá CER 73,6→70,4%, WER 106→97%, nhưng CI ΔCER [−12,6; +7,6] chạm 0 → FAIL; không thay ASR | user 2026-11-06 "Train ASR lớn hơn từ đầu" + "Chạy thử 1 phiên trước" |
| AI-30 | T1.4 | Mở rộng test ASR bóng đá 30 → ~61 đoạn (9 kênh) bằng nhãn người: review_v2 #1–31 (3 kênh test mới, chưa từng train) → chấm lại 1 lần AI-29 phiên 3 theo cổng đăng ký trước | DONE (2026-11-11) — test v2 59 đoạn: phiên 3 CER 74,6→81,2% (ΔCER +6,6 [+0,6; +12,8]) → FAIL, không thay; model mới im quá mức trên tiếng ồn sân; `evidence/AI-30_2026-11-11/` | user 2026-11-09 "hãy làm theo bạn đề xuất" |
| AI-31 | T1.4 | ASR bóng đá: fine-tune từ active `7c497d43` với 28 đoạn bình luận chép tay (v1 21 + v2 7) + replay news, công thức football-replay-v2 bỏ creator | DONE (2026-11-12) — guard đạt (bước 600) nhưng test bóng đá v2: CER 74,6→74,2%, WER 103,3→106,8%, CI ΔCER [−2,3; +2,0] → FAIL, không thay; `evidence/AI-31_2026-11-12/` | user 2026-11-11 "C. Train ngay với 28 đoạn" |
| AI-32 | T1.5 | Highlight vòng 9: thêm 30 video tin tức CC BY (7 kênh train) + test 10 video kênh GIỮ RIÊNG, nhãn người, τ theo thể loại | BLOCKED (2026-11-17) — chờ nhãn người; nhãn test 10 + val 5 dùng chung cho AI-33 | user 2026-11-16 "train nhiều video tin tức" (CC BY, 30+10, giữ riêng kênh) |
| AI-33 | T1.5 | Highlight vòng 10: pretrain Fusion trên Mr.HiSum (1.000 video công khai CC BY 4.0, nhãn Most Replayed) rồi tinh chỉnh bóng đá + tin tức người | BLOCKED (2026-12-07) — pha 1 xong (âm), pha 2 chờ nhãn người test 10 + val 5 | user 2026-11-17 "tìm dataset có sẵn thay vì thủ công" → chọn Mr.HiSum, 1.000 video |
| AI-34 | T1.4 | ASR chưng cất: model thầy Whisper large-v3 + PhoWhisper-large chép → lọc → nhãn giả `TEACHER_PSEUDO_LABEL` → train lại ASR của dự án; pha 1 = đo thầy nguyên bản trên test người chép | DONE (2026-12-14) — ASR active `a0e54b66` (AI-API v3.4) | user 2026-12-10 "đồng ý dùng mô hình khác train cho model của tôi" (ngoại lệ pseudo-label chỉ cho ASR, `.claude/CLAUDE.md`) |
| AI-35 | T1.4 | ASR đo đúng thực tế + giải mã LM: (A) test "video thật" ~50 đoạn người chép (tin tức/nói chuyện/vlog/quay màn hình, kênh chưa từng dùng); (B) chỉnh lại beam + từ điển + bigram AI-26 cho active `a0e54b66` chỉ trên dev; chấm 1 lần theo cổng đăng ký trước | DONE (2026-12-14, âm) — cổng FAIL chỉ ở tốc độ (giải mã max 3,8 s/đoạn 20 s > 2 s); video thật CER 56,1 → 54,4 %, WER 96,8 → 84,0 %; không triển khai; user 2026-12-14 "đợi AI-36" → giữ FAIL, đóng |  user 2026-12-14 "hãy làm theo bạn đề xuất" (đề xuất #2 rồi #1); AI-26, AI-34 |
| AI-36 | T1.4 | ASR chưng cất vòng 2 trên audio đời thường (~30 h CC BY, 6 thể loại, loại kênh test `realworld_v1`): PhoWhisper + Whisper VAD chép, lọc AI-34 giữ nguyên → train từ `a0e54b66`, cổng trên `realworld_v1` | DONE (2026-12-17, âm) — cổng FAIL ở (2) bóng đá: CER 63,35 → 67,44 % (+4,1 điểm > +1,0); (1) video thật PASS 56,1 → 51,7 % (CI95 [−6,0; −2,3]), (3) VIVOS/FLEURS PASS; không triển khai, active giữ `a0e54b66` | user 2026-12-14 "tự nghe hãy bắt đầu train"; AI-34, AI-35 |
| AI-37 | T1.4 | ASR chưng cất v4: dữ liệu v3 giữ nguyên, nhãn giả bóng đá lấy mẫu .35, chọn bước thêm điều kiện val bóng đá < active; cổng = AI-36 | DONE (2026-12-17, âm — bóng đá v3 63,4 → 72,7 %, FAIL; active giữ) | user 2026-12-17 "1 làm hướng 1"; AI-36 |
| AI-38 | T1.4 | Test ASR bóng đá v4 người chép (~120 đoạn, ~30 kênh mới, 1 video/kênh, 4 đoạn/video) thay v3 (mở 2 lần, 57 đoạn/11 video); tái thẩm định ứng viên AI-36/AI-37 trên test mới theo cổng đăng ký trước | DONE (2026-12-18, test không thành — export AI điền + người sửa, `machine_text_shown: true`; không chấm; 99 đoạn chuyển làm dữ liệu train AI-39 theo user) | user 2026-12-17 "hãy theo hướng bạn đề xuất"; AI-37 |
| AI-39 | T1.4 | ASR chưng cất v5 = v3 + 99 đoạn bóng đá AI-38 (AI chép nháp + người sửa, train only); cổng = AI-36 | DONE (2026-12-18, cổng PASS) — ASR active `c74f7ede` (AI-API v3.5) | user 2026-12-18 "vẫn cứ đẩy lên và training"; AI-38 |
| AI-40 | T1.4 | ASR v6: đọc số thành chữ trong nhãn train (sửa chữ số lẫn trong từ "T8M", "B7Y"), khởi tạo active `c74f7ede`; cổng trên đoạn test có số | DONE (2026-12-18, cổng PASS — candidate `4d2c35df` chưa triển khai, chờ user duyệt) | user 2026-12-18 "Hãy làm A và thực hiện B song song"; AI-39 |
| AI-41 | T1.4 | Giải mã beam + LM (AI-26/AI-35) cho active `c74f7ede`, ngưỡng tốc độ nới cho xử lý nền | DONE (2026-12-18, cổng PASS) — ĐÃ TRIỂN KHAI AI-API v3.6 (beam + LM, quality trên nháp greedy) | user 2026-12-18 "Hãy làm A và thực hiện B song song"; AI-35 |
| AI-42 | T1.4 | Triển khai ASR v6 `4d2c35df` cùng LM: chỉnh lại LM trên dev cho v6, so v6+LM với v5+LM đang chạy trên đường phục vụ, đạt thì thay | DONE (2026-12-21) — cổng PASS, đã triển khai (AI-API v3.7) | user 2026-12-18 "hãy làm"; AI-40, AI-41 |
| AI-43 | T1.4 | ASR chưng cất v7: thêm ~30 h lời nói thể thao tiếng Việt (nhãn giả thầy) + cửa sổ "im lặng" nhãn rỗng (không phải tiếng Việt / không lời) → train từ v6 `4d2c35df` | DONE (2026-12-22, âm) — cổng FAIL ở (1) video thật: CER 47,13 → 47,21 % (CI95 ΔCER [−1,4; +2,0]); (2) bóng đá 62,73 → 61,46 % PASS, (3) VIVOS/FLEURS PASS, (4) ký tự rác im lặng 6209 → 404 (−93 %) PASS; không triển khai, active giữ v6 `4d2c35df` | user 2026-12-21 chọn "Chưng cất v7 thêm dữ liệu (Recommended)"; AI-34, AI-36, AI-40, AI-42 |
| AI-44 | T1.4 | Test video thật mới `realworld_v2` (người chép, 36 kênh mới, 72 đoạn: highlight/bình luận, đời thường, ồn/tiếng nước ngoài) + tái thẩm định v7 `96529365` so v6 `4d2c35df` (không kém hơn + giảm chữ rác) | IN_PROGRESS (2026-12-23) — đăng ký trước | user 2026-12-23 "hãy làm theo bạn đề xuất" (hướng 1); AI-43 |
| AI-12 | T1.7 | D18-B: Two-Tower v2 cho sản phẩm (dữ liệu thật → train → quality gate → API) | BLOCKED ⇐ bundle INT-13 (phần độc lập xong 2026-10-26) | dữ liệu tương tác thật từ Codex (đề xuất INT-13) |
| AI-09 | T1.7 | Two-Tower phía AI: embedding, schema, export, version, kiểm thử dữ liệu; chỉ sandbox (D14) | DONE (2026-10-26; sandbox + artifact; product → AI-12 theo D18) | HC-04 (sandbox READY) |
| AI-02 | T1.4 | ASR domain: 02a đề xuất 53 clip · 02b người duyệt · 02c intake/train | DONE (02a 2026-10-27 · 02b user duyệt 51/60 2026-10-28 · 02c guard loại, không promote) · D23 dừng cho MVP | — |
| AI-03 | T1.6 | Mini-GPT: 03a Claude soạn summary 40 clip · 03b người duyệt · 03c train/eval | DONE (03a 2026-10-26 · 03b Claude duyệt theo D22 2026-10-27 · 03c không promote, người chấm 1.6/5) · D23 dừng cho MVP | — |
| AI-04 | T1.8 / T4.3 | Đo VRAM sơ bộ Kaggle T4 (PRELIMINARY) | DONE — PRELIMINARY_T4 (2026-10-26; nghiệm thu 3060 vẫn mở) | AI-06 (DONE) |
| AI-05 | T5.3 | Số liệu evaluation cho luận án | DONE (user duyệt 2026-11-16; đợt 2 xong, §1–9 SO_LIEU_LUAN_AN_v2) — user chọn đo cả 4 nhóm §7 (highlight mAP/ρ/IoU, ASR RTF + Two-Tower, Siamese R@1/5/mAP, ablation GPU) + cập nhật bảng theo ASR `7c497d43`/MiniGPT `8a62e953` + AI-24…31 | AI-02, AI-03, AI-04 |
| AI-08 | — | Dọn dẹp dữ liệu/artefact làn AI an toàn (lặp lại sau mỗi đợt train) | TODO lặp lại (đợt #1 2026-10-26, #2 2026-10-30, #3 2026-11-16 DONE) | không job/server nào đang dùng; user duyệt danh sách |

Thứ tự đề xuất (tối đa 1 IN_PROGRESS, cập nhật D14–D17): AI-10 → AI-07 → release (user duyệt) → AI-01 công bố API_READY; song song khi chờ: AI-09 (phần không cần mapping: schema/version/test), AI-03a, AI-02a, AI-04.
AI-08 (dọn dẹp) chạy sau mỗi đợt train xong hoặc khi một ổ chạm `BLOCKED_RESOURCE`; luôn qua manifest + user duyệt.

Hoàn thành trước tách làn (bằng chứng ở INVENTORY mục 3, 5): T1.1, T1.2, T1.3, T1.4 (DoD metric), T1.5, T1.7 = DONE;
T1.6, T1.8, T4.3 = PARTIAL. Không tạo lại các task này.

Quyết định user 2026-10-26 áp dụng cho làn này: AI-02 (Claude chỉ chuẩn bị/đề xuất, không tự HUMAN_VERIFIED), AI-03 (Claude soạn 40 summary, lưu nguồn/bằng chứng/trạng thái duyệt, không dùng dữ liệu giả để DONE), AI-04 (Kaggle T4 chỉ là sơ bộ, không thay nghiệm thu RTX 3060), AI-06 (ưu tiên; phân biệt 4 mức sẵn sàng, không API_READY khi chưa kiểm chứng). Xem `coordination/PROJECT_STATUS.md` mục 5.

Nhãn kiểm duyệt dữ liệu (AI-02/AI-03): `MACHINE_DRAFT` (máy sinh: Whisper/ASR) · `CLAUDE_PROPOSED` (Claude đề xuất/soạn) · `HUMAN_VERIFIED` (chỉ user/người duyệt gán, có file export làm bằng chứng) · `REJECTED`.

---

### AI-00 — Thiết lập tách làn + kiểm kê
- T gốc: — | Owner: claude | Status: DONE
- Depends on: — | Blocks: mọi task AI-xx, INT-xx
- Acceptance: `coordination/**`, `AGENTS.md`, `.claude/CLAUDE.md`, master plan §0/§3 đồng bộ; 2 worktree/branch; kiểm kê có bằng chứng.
- Evidence: VERIFIED-NOW 2026-10-26 — ai-core 285 passed, inference 37 passed/1 skipped, 6 ckpt nạp thật, Go/CMS/Client build PASS (INVENTORY §1).
- Commits: commit baseline tách làn (`git log --grep "split lanes"`)
- Checkpoint: xem SESSION.md

### AI-01 — Phát hành AI API Contract v1
- T gốc: T1.8 | Owner: claude | Status: DONE (2026-10-26, release #2) — contract v1.2: 6 endpoint `API_READY` hiệu lực khi release #2 lên `master`
  (D16: code trên master + :8001 UP + smoke PASS); recommendation `DRAFT` (D14). Nếu user không duyệt push → quay lại REVIEW.
- Depends on: AI-06 | Blocks: INT-03 (DONE), mọi dòng `INTEGRATED_REAL` mới trong matrix Codex
- Acceptance:
  1. `coordination/claude/api/inference_openapi.json` export từ `app.main:app.openapi()` (không sửa tay).
  2. `coordination/claude/api/examples/<endpoint>.{request,response,error}.json` sinh từ chạy thật checkpoint thật cho 6 endpoint + `/health` (search/recommendation cần Milvus — chạy khi Codex bật stack, hoặc ghi rõ chưa có).
  3. `AI_API_CONTRACT.md` → v1.0: mọi endpoint có schema, ràng buộc chiều (vision 256-d, audio 64-d…), error codes, model + SHA256, `API_READY` cho endpoint đã có ví dụ thật.
  4. Smoke checkpoint thật đưa vào `inference-service/tests` (opt-in theo env) để release gate chạy lại được.
  5. Append bàn giao vào `coordination/claude/HANDOFF_OUT.md`.
- Evidence (VERIFIED-NOW 2026-10-26, chi tiết `coordination/claude/evidence/AI-01_2026-10-26/README.md`):
  1. `inference_openapi.json` export `app.main:app.openapi()`; export lại sau sửa code → `cmp` giống hệt.
  2. `examples/` 23 file sinh bởi `tests/test_live_smoke.py` (`INFERENCE_EXAMPLES_DIR`) trên uvicorn startup production, Milvus thật, media thật → 6/6 PASS.
     Recommendation: ví dụ 503 thật (collection `user_recommendation_embeddings` không tồn tại) → `DRAFT`.
  3. Contract v1.0: `API_READY` health/vision/asr/highlight/completions/search; recommendation `DRAFT`; sửa tài liệu cho khớp code
     (reco cold-start 503, vision ảnh hỏng 503 vs search 422, `thumbnail_url` tương đối, `degraded` dính).
  4. `tests/test_live_smoke.py` opt-in `INFERENCE_LIVE_URL`: real media 6/6 PASS, synthetic 6/6 PASS; suite mặc định 37 passed / 7 skipped.
  5. REL v1.0 trong HANDOFF_OUT.
  - Bug sửa: search đầu tiên sau startup 503 `DEADLINE_EXCEEDED` (timeout 1 s, query đầu sau load 474 ms → >1 s khi Milvus lạnh) → warmup trong lifespan.
- Follow-up (chưa làm, cần user): tạo/nạp `user_recommendation_embeddings` (`ai_core/scripts/export_two_tower_milvus.py` ghi vào Milvus stack Codex, ID từ dataset train);
  ngữ nghĩa `degraded` dính; cache `_milvus_collection` giữ cả None tới restart.
- Commits: 3fd0259 (nhận task), 2d34c24 (code + contract v1.0 + examples + REL) | Checkpoint:
  ```
  Lane: claude
  Changed: inference-service/app/{main.py,visual_index.py}, inference-service/tests/test_live_smoke.py, coordination/claude/api/{AI_API_CONTRACT.md,inference_openapi.json,examples/**}, coordination/claude/{HANDOFF_OUT.md,TASKS.md,SESSION.md,evidence/AI-01_2026-10-26/**}
  Verified: live smoke real media 6/6 + synthetic 6/6 PASS (startup production, Milvus thật); pytest tests/ 37 passed 7 skipped; openapi cmp unchanged
  Contract touched: yes (AI-API v1.0; schema không đổi)
  Next safe task: AI-07
  ```

### AI-02 — ASR domain adaptation (T1.4 follow-up)
- T gốc: T1.4 | Owner: claude | Status: 02a DONE · 02b DONE (user duyệt 51/60, 2026-10-28) · 02c DONE — guard loại, KHÔNG promote · **D23: dừng cải thiện cho MVP** (sau MVP: thu thêm audio domain có người duyệt)
- Tiến độ duyệt (ghi 2026-10-26): **7/60 đã duyệt, 53/60 còn phải kiểm tra** — số 7/60 là tiến độ trang review hiển thị
  (lưu localStorage Chrome, `http://127.0.0.1:8891/asr_review_v2/index.html`); **chưa có file JSON export** nào
  (Downloads không có `asr_expansion_review_v2*.json`) → bằng chứng file hiện là 0/60. Gói dữ liệu:
  `D:/data_training_ai/asr_domain_expansion_v2_20261022/` (60 WAV/MP4 20 s, 180 bản nháp Whisper = `MACHINE_DRAFT`).
- **AI-02a — Claude chuẩn bị + đề xuất (TODO):** cho 53 clip chưa duyệt, ưu tiên 9 clip trùng lời máy + 25 clip bị cờ:
  đề xuất sửa chữ/chuẩn hóa theo `docs/T1.4_asr_label_contract.md`, ghi lý do, nhãn `CLAUDE_PROPOSED` trong file riêng
  (không ghi đè nháp gốc, không ghi vào kết quả duyệt của user). Claude không nghe được audio → đề xuất chỉ dựa trên văn bản,
  phải ghi rõ giới hạn này. Acceptance: file đề xuất + hash nguồn + test strict-intake vẫn từ chối mục chưa `HUMAN_VERIFIED`.
  Evidence 02a (VERIFIED-NOW 2026-10-27, `docs/T1.4_asr_claude_proposals.md`, `data/manifests/asr_claude_proposals_v1.json`): 60/60 clip
  (13 EXCLUDE_CANDIDATE gồm 9 nháp ảo giác Whisper, 30 CORRECTION, 17 LISTEN_ONLY), hash audio/video/nháp + hash packet; chữ số trùng nháp 100%;
  0 verified; file D: SHA `9ade1bb4…` không ghi đè; intake `test_claude_proposed_transcript_is_never_approved` (2 case) → 40 passed.
- **AI-02b lần 1 (export v2, 2026-10-27, `received_87a7eb6fd111`, SHA `87a7eb6f…`): KHÔNG intake** — 60/60 xác nhận nhưng 57 giống hệt nháp Whisper
  (gồm 10 câu ảo giác 'Để không bỏ lỡ…'/'Đi nào?', chuỗi lặp, lỗi chính tả rõ) → nhãn = Whisper, vi phạm §0. User chọn duyệt lại bản gọn.
  Trang v3 `asr_review_v3` (`prepare_expansion_review_v3.py`, test 10 passed + kiểm trình duyệt): 57 clip xếp ưu tiên 11/26/20, điền sẵn gợi ý Claude,
  **chỉ cho xác nhận sau khi audio phát hết** (`audio_played_full` trong export). 3 clip user đã sửa giữ từ v2. Intake 02c sẽ yêu cầu `audio_played_full=true`.
- **AI-02b/02c (VERIFIED-NOW 2026-10-28, `docs/T1.4_asr_domain_replay_v2.md`):** export `86f0ce11…` 51 xác nhận / 9 loại (không lời); intake chặt 13 test;
  domain replay v2 (81 clip) trên Kaggle T4: domain WER 91.26→83.71, VIVOS hết hồi quy (28.75→28.55) nhưng FLEURS kém ~2 điểm → guard loại mọi bước,
  parent133 giữ nguyên, ASR active không đổi. Evidence `evidence/AI-02_2026-10-28/`. Commits 72405c9, 2bc1785, (commit kết quả).
- **AI-02b — người duyệt (gốc):** user nghe/sửa/xác nhận hoặc loại từng clip, xuất JSON thật. Chỉ mục user xác nhận
  mới là `HUMAN_VERIFIED`. Claude **không** tự gán.
- **AI-02c — intake + train (BLOCKED ⇐ 02b):** strict intake giữ machine-assisted provenance/coverage/train-only vocab/CTC/split guard;
  1 thí nghiệm bounded; chỉ promote khi guard VIVOS/FLEURS/domain không hồi quy; không chọn theo test.
- Blocks: AI-05; chất lượng phụ đề video thật phía Codex (không chặn tích hợp kỹ thuật).
- Evidence: lịch sử bên dưới + `docs/T1.4_*.md`. Checkpoint active `8f87986781cf…` giữ nguyên (HOLD PROMOTION).
- Commits: `15976b3` (trước tách làn)
- Checkpoint: Next safe task = AI-02a (không phụ thuộc user); 02b chờ user.

### AI-03 — Mini-GPT human quality gate (T1.6)
- T gốc: T1.6 | Owner: claude | Status: 03a DONE · 03b DONE theo D22 (Claude duyệt, 2026-10-27) · 03c DONE — KHÔNG promote; cổng người ≥3/5 chưa đạt · **D23: dừng cho MVP, tóm tắt = bản nháp admin duyệt**
- Nguồn 40 clip real-domain (30 train / 10 val, ngoài frozen30): `data/manifests/minigpt_real_domain.json`; transcript user đã rà
  (export SHA `860f8068d0bd…`, 40 transcript/39 sửa) — `docs/T1.6_whisper_review_intake.md`.
- **AI-03a — Claude soạn summary 40 clip (TODO, theo quyết định user 2026-10-26):** soạn từ transcript user đã rà; mỗi mục lưu
  clip ID, hash media + hash transcript nguồn, văn bản summary, số BPE token (≤95), người/công cụ tạo = Claude + ngày,
  nhãn `CLAUDE_PROPOSED`. Lưu file riêng trên D: + manifest `data/manifests/` + báo cáo `docs/T1.6_*`; không ghi đè dữ liệu cũ.
  Acceptance: đủ 40 mục, hash khớp nguồn, strict intake từ chối dùng làm target khi chưa `HUMAN_VERIFIED`.
  Evidence 03a (VERIFIED-NOW 2026-10-26, `docs/T1.6_claude_summaries.md`, `data/manifests/minigpt_claude_summaries_v1.json`): 40/40 mục, hash audio/video
  từ export `860f8068…` + hash transcript nguồn, BPE mean 46.2 / max 58 (tokenizer active), 40/40 câu kết thúc, `verified=false`, `CLAUDE_PROPOSED`;
  file D: SHA `978a32e0…` (không ghi đè); intake `test_gate_refuses_claude_proposed_summaries` (2 case, kể cả verified=true giả) → 22 passed.
  Lưu ý cho người duyệt: 2 mục trùng lời chào kênh, 2 mục transcript rất nhiễu (doc). Script: `dist/kaggle/kernel-minigpt-domain/build_claude_summaries.py`.
- **AI-03b — DONE theo D22 (2026-10-27):** Claude duyệt (không phải người): 38 đạt, 1 sửa (`dom_sTeS-7km_NM_1` bỏ suy diễn), 1 loại
  (`dom_p7FlzMrLDSo_1` trùng transcript). File `D:/.../claude_review_d22_v1/claude_reviewed_summaries_v1.json` SHA `bf1ee8ec…`, provenance `claude_drafted_claude_reviewed`.
  Baseline CLAUDE_JUDGE (`evidence/AI-03_2026-10-27/judge_baseline.json`): MiniGPT active với transcript sạch 1.44/5 (val 1.50), với ASR active 1.0/5 (40/40 bịa);
  ASR active CER 0.584 / candidate 0.481 trên 40 clip. Hiệu chuẩn 30 clip người chấm: judge 1.0 vs người 1.6 — 5 bất đồng đều là câu bịa trôi chảy.
- **AI-03c (VERIFIED-NOW 2026-10-27, `docs/T1.6_d22_domain_finetune.md`):** Kaggle T4 mixed replay + 29 cặp D22 ×8, guard News PASS (0.232→0.322, step 120,
  2.19 GiB). Candidate `62974ef8…` (D:, không thay active). CLAUDE_JUDGE domain val: sạch 1.5→1.8, ASR 1.0→1.0; ROUGE sạch 0.126→0.125; train học thuộc.
  KHÔNG promote. Nút thắt = ASR (CER 0.584 video thật) → cần AI-02b (người nghe). Commits 054e2af, 77e3af8, (commit kết quả).
- *(Gốc)* **AI-03b — người duyệt:** user duyệt/sửa/loại từng summary → `HUMAN_VERIFIED`.
  ⚠ Ràng buộc dự án (`my-agent/agent/instructions.md` §1: "không pseudo-label từ model ngoài"): summary do Claude soạn là
  output của model ngoài → chỉ được làm target train/eval sau khi người duyệt từng mục **và** provenance ghi rõ
  `claude_drafted_human_verified`. Mục chưa duyệt không bao giờ được dùng.
- **AI-03c — train/eval bounded (BLOCKED ⇐ 03b):** guard clean+ASR không hồi quy; cổng cuối vẫn là human mean ≥3/5 trên video thật
  mới, điểm do người chấm (summary Claude soạn **không** thay điểm chấm của người). Không tune trên frozen test, không hạ ngưỡng.
- Blocks: AI-05; chất lượng summary phía Codex (không chặn tích hợp kỹ thuật).
- Evidence: ROUGE-L News PASS (0.2023 vs 0.1871), shared human 1.6/5 FAIL. Candidate mixed300 `70ec4790…` giữ riêng; active `cf9cfa71…`.
- Commits: `15976b3`
- Checkpoint: Next safe task = AI-03a.

### AI-04 — Đo VRAM sơ bộ trên Kaggle T4 (AI-GATE điều kiện 4, T4.3 phần GPU)
- T gốc: T1.8, T4.3 | Owner: claude | Status: DONE — mức PRELIMINARY_T4 (2026-10-26). AI-GATE đk 4 / T4.3 GPU vẫn PARTIAL (cần RTX 3060).
- Depends on: AI-06 (đúng 6 checkpoint active + SHA). Máy local chỉ Intel UHD 630.
- Cách đo: notebook Kaggle private, GPU T4; nạp đúng 6 checkpoint active (SHA khớp contract) + 20 request tuần tự đủ 6 loại,
  đo `torch.cuda.max_memory_allocated/reserved` sau nạp và sau mỗi request; tải output về trước khi push version kế
  (memory: Kaggle chỉ giữ output bản mới nhất).
- Acceptance (PRELIMINARY): báo cáo `docs/T4.3_bao_cao.md` ghi rõ GPU (T4 16 GB), driver/CUDA, torch, dtype (fp16/fp32), batch,
  danh sách request, số đo peak/tail; kết luận ghi nhãn `PRELIMINARY_T4`.
- **Không thay nghiệm thu:** AI-GATE điều kiện 4 và T4.3 vẫn `PARTIAL` cho tới khi đo trên RTX 3060 (hoặc user duyệt riêng kết quả T4
  thay thế). T4 không chứng minh hành vi trên 3060 12 GB.
- Blocks: INT-07 (T5.1 GPU) chỉ ở mức nghiệm thu cuối; Codex có thể chạy bản CPU trước.
- Evidence (VERIFIED-NOW 2026-10-26, `docs/T4.3_bao_cao.md` mục AI-04, `coordination/claude/evidence/AI-04_2026-10-26/`):
  Kaggle private kernel `traininghighlight/ai-vram-t4-run-v1` v3, 2×T4 (đo GPU 0), driver 580.178.04, CUDA 12.8, torch 2.11.0+cu128, fp16; 6 ckpt SHA khớp contract;
  20 request tuần tự (vision 32 frame, ASR 25 s, highlight 120 s, completions map-reduce, Siamese 32) 20/20 OK. Sau nạp: nvidia-smi 305 MiB; peak 347 MiB
  (PyTorch reserved 210, allocated 133); tail allocated 82 MiB ổn định. Dry-run CPU cục bộ trước khi push. v1 (input nhỏ) → v2 (input xấu nhất) → v3 (+nvidia-smi).
- Commits: 06dcb0e (nhận task), 3a380dc (kernel+builder), 4b47b5a (v2), c5d0e60 (v3), 9918151 (báo cáo) | Checkpoint:
  ```
  Lane: claude
  Changed: dist/kaggle/kernel-vram-t4/{build_dataset.py,run_vram_t4.py,kernel-metadata.json}, docs/T4.3_bao_cao.md, coordination/claude/{TASKS,SESSION,HANDOFF_OUT}.md, evidence/AI-04_2026-10-26/**
  Verified: Kaggle T4 v3 20/20 OK, peak nvidia-smi 347 MiB ≤ 4096; SHA 6 ckpt khớp; CPU dry-run 5/5
  Contract touched: no
  Next safe task: AI-03a (Claude soạn 40 summary, CLAUDE_PROPOSED) / AI-02a
  ```

### AI-10 — Health/degraded đúng ngữ nghĩa (D15)
- T gốc: T1.8 | Owner: claude | Status: DONE (2026-10-26)
- Depends on: — | Blocks: AI-07 (kiểm health/readiness)
- Việc: input không hợp lệ (400/422, ảnh/audio không đọc được, lệch chiều highlight) không đánh dấu model degraded; chỉ lỗi inference thật/timeout mới đánh dấu;
  dependency (Milvus visual/recommendation: unavailable/missing_collection) có trạng thái riêng; degraded + dependency tự phục hồi khi gọi thành công / Milvus
  sửa xong (không cache thất bại vĩnh viễn). Giữ tương thích: status code hiện có giữ nguyên; field mới trong `/health` chỉ thêm (minor version) + REL cho Codex.
- Acceptance: test cho validation error, model failure, dependency unavailable, recovery; suite inference PASS; live smoke PASS; contract + openapi cập nhật.
- Evidence (VERIFIED-NOW 2026-10-26, `coordination/claude/evidence/AI-10_2026-10-26/README.md`): `tests/test_health_status.py` RED 9 ERROR → GREEN 9/9;
  `pytest tests/` 46 passed / 7 skipped; live smoke startup production :8011 + Milvus thật 2 lượt liên tiếp 6/6 PASS, `/health` sau đó
  `degraded=[]`, `dependencies={recommendation_index: missing_collection, visual_index: ok}`; OpenAPI diff chỉ thêm `HealthResponse.dependencies` (default `{}`).
  Contract v1.1-rc1 DRAFT + REL trong HANDOFF_OUT.
- Commits: 379c2f0 (nhận task), 0e5a3da (code + test + contract) | Checkpoint:
  ```
  Lane: claude
  Changed: inference-service/app/{main,registry,schemas,services}.py, tests/{test_health_status,test_live_smoke}.py, coordination/claude/{api/**,evidence/AI-10_2026-10-26/**,HANDOFF_OUT.md,TASKS.md,SESSION.md}
  Verified: health tests 9/9; suite 46 passed 7 skipped; live smoke 2×6/6 PASS
  Contract touched: yes (AI-API v1.1-rc1 DRAFT, chỉ thêm field /health.dependencies)
  Next safe task: AI-07
  ```

### AI-11 — HO-01: Vision `video_id` + index frame từ data URI (Codex RE:HC-05 chọn phương án b)
- T gốc: T1.8 / T4.2 | Owner: claude | Status: DONE (2026-10-26)
- Depends on: HO-01 | Blocks: INT-11 (real upload → vision/index/search trên topology host/Docker), release #2
- Việc: field optional `video_id` trên VisionRequest; có `video_id` + data URI/base64 → index Siamese frame theo thứ tự request = giây 0,1,2…,
  thumbnail MinIO `thumbnails/<video_id>/<8 số>.jpg`, payload/collection/metric/index giữ nguyên; nhánh ingest path cũ giữ nguyên. Xác nhận ASR đọc WAV
  qua MinIO presigned `http://localhost:9000/...`. Contract minor (chỉ thêm field) + RE:HO-01.
- Acceptance: unit test index data URI (thứ tự/timestamp/key/payload, thiếu video_id → không index, video_id sai → 422/503 không degraded);
  live :8001: vision có video_id → frame vào Milvus, search thấy video đó; ASR presigned URL 200.
- Evidence (VERIFIED-NOW 2026-10-26, `coordination/claude/evidence/AI-11_2026-10-26/README.md`): test_visual_search RED 2 → GREEN; suite 51 passed / 7 skipped;
  live :8001 vision video_id → 3 row Milvus giây 0/1/2 + 3 thumbnail, search → `vid_ai11probe` giây 1 sim 1.0, ASR presigned localhost:9000 → 200;
  dữ liệu probe đã dọn (0 row/0 thumbnail); smoke :8001 6/6; OpenAPI chỉ thêm `VisionRequest.video_id`. RE:HO-01 trong HANDOFF_OUT.
- Commits: bc3ec2f (nhận task), 3b44592 (code + test + contract v1.2-rc1) | Checkpoint:
  ```
  Lane: claude
  Changed: inference-service/app/{visual_index,schemas,services}.py, tests/test_visual_search.py, coordination/claude/{api/**,evidence/AI-11_2026-10-26/**,HANDOFF_OUT.md}; .env local (MINIO_*)
  Verified: unit 4 mới PASS; suite 51/7; live probe :8001 index+search+ASR presigned PASS, đã dọn
  Contract touched: yes (v1.2-rc1, chỉ thêm VisionRequest.video_id)
  Next safe task: release #2 (user duyệt push)
  ```

### AI-44 — Test `realworld_v2` (người chép) + tái thẩm định v7
- T gốc: T1.4 | Owner: claude | Status: IN_PROGRESS (2026-12-23) | user 2026-12-23 "hãy làm theo bạn đề xuất" (hướng 1 sau AI-43: test mới, cổng
  "v7 không kém v6 trên video thật, và chữ rác giảm", đạt thì triển khai).
- **Vì sao là cổng mới, không phải nới cổng cũ:** AI-43 FAIL giữ nguyên. Kết luận chỉ dựa trên dữ liệu mới, chưa ai nghe/giải mã. Câu hỏi đổi từ
  "tốt hơn" sang "không kém hơn" SAU khi đã thấy kết quả AI-43 (realworld_v1 +0,08; im lặng −93 %) — ghi rõ khi báo cáo.
- **Đăng ký trước (2026-12-23, trước khi tìm/nghe/giải mã bất kỳ video nào):**
  1. Nguồn: YouTube CC BY (kiểm giấy phép khi tải), 1 video/kênh, 2 đoạn × 20 s tại 1/3 và 2/3 độ dài. 30 video = 60 đoạn: **S** 10 video highlight /
     bình luận / bản tin thể thao tiếng Việt; **D** 12 video đời thường (tin tức, nói chuyện, vlog, review, bài giảng); **N** 8 video ồn / bình
     luận tiếng nước ngoài. S, D: 3–60 phút, tiêu đề có chữ tiếng Việt; N: 2–30 phút, tiêu đề không có chữ tiếng Việt.
  2. Chọn máy móc: xáo seed 44 theo nhóm, lấy lần lượt tới đủ số; video lỗi tải / sai giấy phép → video kế trong thứ tự đó. Không nghe để chọn.
  3. Kênh LOẠI (assert, tên chuẩn hóa + id video): realworld_v1, pool bóng đá AI-25/28/34, AI-34 phase 2, AI-36, AI-38, AI-43 (gồm quiet_holdout), news AI-02.
  4. Chép: trang ô trống, không chữ máy; người chép xác nhận không dùng AI / phụ đề tự động. Ba lựa chọn: "đã chép" / "không có lời tiếng Việt" /
     "có lời tiếng Việt nhưng không nghe rõ" (loại khỏi mọi phép chấm). Nếu export hoặc người chép cho biết đã dùng chữ máy → không chấm.
  5. Đóng băng `realworld_v2_test.json` (sha256) trước khi chấm. Chỉ test, không bao giờ train/val/tinh chỉnh.
- **Bổ sung (2026-12-23, sau khi thấy tiêu đề, TRƯỚC khi nghe/giải mã):** S 10 → 13, D 12 → 15 video, lấy tiếp theo đúng thứ tự xáo cũ (tổng 36
  video, 72 đoạn), vì nhóm S lẫn karaoke / đua ghe có thể không có lời → sợ thiếu 36 đoạn. Không bỏ hay thay video nào. Cổng, hiệu lực giữ nguyên.
- **Hiệu lực:** ≥ 36 đoạn "đã chép" từ ≥ 18 kênh VÀ ≥ 8 đoạn "không có lời tiếng Việt". Thiếu → không kết luận, không triển khai.
- **Cổng (chấm 1 lần, greedy cả hai, `lex(verbalize(·))`, bootstrap ghép cặp theo VIDEO 2000 lần seed 1337):** (1) đoạn đã chép: cận trên CI95
  ΔCER (v7 − v6) ≤ +2,0 điểm; (2) đoạn không có lời tiếng Việt: tổng ký tự v7 ≤ 0,5 × v6. Báo thêm: ước lượng điểm, WER, từng nhóm S/D/N.
  Biên 2,0 chọn theo cỡ mẫu: CI AI-43 trên 47 đoạn rộng khoảng ±1,7 điểm; đây là ~4 % tương đối của CER ~47 %.
- **Đạt cả hai →** quy trình AI-42 (chỉnh LM trên dev, `served_compare` v7+LM so v6+LM theo ngưỡng AI-42, parity, contract v3.8) rồi triển khai.
  Không đạt → giữ v6, v7 đóng.
- **Tiến độ (2026-12-23, VERIFIED-NOW):** 72 đoạn / 36 kênh (S 26, D 30, N 16), 1 video bị bỏ qua (chưa công chiếu); chưa ai nghe, chưa giải mã.
  Trang `Downloads/AI-44_chep_video_that.html` đã thử trên trình duyệt (phát, lưu, xuất). `freeze_and_score.py` chốt trước khi có bản chép. CHỜ người chép.
- **Giới hạn ghi trước:** không kém hơn ≠ tốt hơn; v7 không sửa chính tả tên tiếng Anh; 1 người chép.

### AI-43 — ASR chưng cất v7: lời nói thể thao + cửa sổ im lặng
- T gốc: T1.4 | Owner: claude | Status: DONE (2026-12-22, âm — cổng FAIL ở (1), không triển khai) | user 2026-12-21 (sau thử v6 + LM trên video Việt Nam – Jordan và
  một highlight bình luận tiếng Anh: "các từ tiếng anh còn sai nhiều hãy tiếp tục cải tiến"; đo: LM đã biết tên (JORDAN 300, FIFA 851…), từ
  nước ngoài chỉ 2,4 % / 4,5 % số từ realworld_v1 / bóng đá v3, v6+LM khôi phục 3/110) → chọn "Chưng cất v7 thêm dữ liệu (Recommended)".
  Ngoại lệ nhãn giả ASR AI-34 (`.claude/CLAUDE.md`) áp dụng nguyên điều kiện; nhãn rỗng do thầy quyết định cũng là nhãn giả, chỉ train.
- **Giả thuyết:** (a) thêm lời nói thể thao (bình luận, bản tin, tọa đàm) có tên riêng viết đúng → giảm lỗi bóng đá + tên; (b) AI-37 cho thấy
  nhãn giả chỉ giữ đoạn nói rõ nên model không học "im khi không có tiếng Việt" → chữ rác trên ồn / tiếng Anh (INT-73 `vid_dnq956dfubda`);
  thêm cửa sổ nhãn rỗng dạy model im lặng.
- **Đăng ký trước (2026-12-21, trước khi tìm/tải/giải mã bất kỳ video nào):**
  1. Nguồn A (lời nói thể thao tiếng Việt, ~30 h): YouTube CC BY (kiểm giấy phép khi tải), video 3–60 phút, ≤ 40 phút/kênh, tiêu đề có chữ
     tiếng Việt, xáo seed 43, ≤ 30 h. Truy vấn: bình luận bóng đá, highlight bóng đá bình luận, bản tin thể thao, tin bóng đá, nhận định
     trước trận, phân tích chiến thuật bóng đá, tọa đàm bóng đá, bình luận V-League, bóng đá phủi bình luận, futsal bình luận, bình luận bóng
     chuyền, bản tin thể thao tối.
  2. Nguồn B (không phải tiếng Việt / không lời, ~5 h): YouTube CC BY, video 2–30 phút, ≤ 20 phút/kênh, tiêu đề KHÔNG có chữ tiếng Việt;
     truy vấn: football highlights commentary, premier league highlights, match highlights extended, football crowd atmosphere, stadium
     chants. Xáo seed 4343, ≤ 5 h.
  3. Kênh LOẠI (assert): 13 kênh `realworld_v1`, pool bóng đá AI-25/28/34, `phase2_selection.json` AI-34, `selection.json` AI-36,
     `football_v4_selection.json` AI-38, nguồn news AI-02.
  4. Nhãn giả: kernel MỚI `asr-pseudo-label-v3` = `pseudo_label.py` v2 giữ nguyên thầy, cửa sổ 20 s và MỌI ngưỡng giữ nhãn; chỉ thêm (i)
     Whisper large-v3 `detect_language` trên từng cửa sổ, (ii) cửa sổ **im lặng** = P(vi) < 0,05 HOẶC (checker VAD rỗng VÀ max no_speech_prob
     của thầy ≥ 0,8) → lưu FLAC, nhãn "" (provenance `QUIET_WINDOW` + đặc trưng). Nghe kiểm 30 cửa sổ giữ + 20 cửa sổ im lặng (seed 4343):
     sang train khi giữ sai nhiều/không lời ≤ 6/30 và im lặng có tiếng Việt rõ ≤ 2/20.
  5. Giữ riêng: kênh B xếp theo tên, mỗi kênh thứ 5 (≈ 20 %) không bao giờ train → tập `quiet_holdout` (mọi cửa sổ im lặng của các kênh đó).
  6. Train recipe `asr-pseudo-distill-v7` = packet v6 nguyên vẹn + `sport_pseudo` (nhãn giả A, qua `verbalize`, bỏ dòng ký tự ngoài vocab
     136 — đếm) + `quiet` (cửa sổ im lặng A + B trừ holdout, nhãn ""). Khởi tạo v6 `4d2c35df`, seed 1337, 4000 bước, eval 500, lr 1e-4, batch
     4 × accum 4. Lấy mẫu: vivos .15 / fleurs .1 / mls .05 / news .1 / nhãn giả bóng đá .15 / nhãn giả đời thường .2 / football_corrected .05 /
     **sport_pseudo .15 / quiet .05**. Loss CTC nhãn rỗng chia cho số khung đầu ra (hiện chia cho max(độ dài nhãn, 1) = 1 → một cửa sổ 20 s
     nặng ~250× dòng thường); nhãn ≥ 1 ký tự không đổi. Chọn bước = luật v3 với chấm `lex(verbalize(·))` như v6.
- **Cổng (chấm 1 lần, greedy cả hai, `lex(verbalize(·))`, bootstrap ghép cặp 2000 seed 1337):** (1) realworld_v1 CER v7 < v6, cận trên CI95
  ΔCER < 0; (2) bóng đá v3 ≤ v6 + 1,0 điểm; (3) VIVOS/FLEURS ≤ v6 + 1,0; (4) `quiet_holdout`: tổng ký tự phát ra v7 ≤ 0,5 × v6. Báo thêm: WER,
  số từ nước ngoài trong ref được khôi phục. Đạt → triển khai theo AI-42 (chỉnh LM trên dev, so đường phục vụ với v6 + LM, parity, contract).
- **Giới hạn ghi trước:** realworld_v1 / bóng đá v3 dùng nhiều lần; không có test bóng đá mới người chép (v4 hỏng AI-38); nhãn rỗng do thầy
  quyết định có thể nuốt lời nói nhỏ; cổng (1) có thể trượt dù bóng đá tốt hơn.
- **Tiến độ (2026-12-22, VERIFIED-NOW):** tải A 74 video 15,2 h / 68 kênh (luật kênh ≤ 40 phút + pool nhỏ → dưới mức ~30 h; không mở rộng
  truy vấn sau đăng ký), B 38 video 4,7 h / 28 kênh (1 video công chiếu không tải được). Kernel `asr-pseudo-label-v3` (UI, 4,8 h): 3630 cửa
  sổ → giữ 1037 (5,75 h, 56 kênh), im lặng 1434 (A 3,12 h + B 4,7 h; mọi cửa sổ qua luật P(vi) < 0,05). Nghe kiểm (Thanh Lan, trang hiện chữ
  máy): giữ đúng 22 / nhẹ 7 / nhiều 1 / không lời 0; im lặng 20/20 không có tiếng Việt → ĐẠT. Ghi chú người nghe: thầy chép tên nước ngoài
  theo âm Việt ("pa hằng sơ", "in đô nê si a") → v7 không học được chính tả Latin của tên. Đóng gói: sport 987 dòng 5,47 h, im lặng 1280 dòng
  6,98 h, holdout 154 cửa sổ (5 kênh B); bỏ 43 cửa sổ video `Lgjr2LQZzw4` đã là nhãn giả AI-34 (kênh đổi tên "JB.Nguyễn Hùng" → "JB Nguyễn
  Hùng" lọt lọc tên; không kênh test/val nào trùng theo id/tên/tên chuẩn hoá). Kernel `asr-pseudo-distill-guarded-v7` đang train.
  `gate_score.py` chốt trước khi có checkpoint.
- **Kết quả (2026-12-22, VERIFIED-NOW) — cổng FAIL, không triển khai:**
  1. Kernel v7: version 1 lỗi tìm `nonspeech_audio` (bd146a5), version 3 lỗi sha khi gộp `windows/` (v3 cắt lại 43 cửa sổ video v1/v2 cùng tên
     → ghi đè; f9fae72 chọn bản khớp `audio_sha256`), version 4 COMPLETE: 7941 s T4, VRAM 1,21 GB, chọn bước 3000 (val sel WER 0,5067 →
     0,4965), candidate `96529365d1d6d277714d8ff81aa7934ee142e3166a6c76d91c06c3076ecf95d0` (ngoài git, `D:/tmp/ai43/v7out`).
  2. `gate_report.json` (1 lần, greedy cả hai): realworld_v1 CER 47,13 → 47,21 % (ΔCER +0,08, CI95 [−1,40; +2,00]) **FAIL (1)**, WER 80,98
     → 79,46 %; bóng đá v3 62,73 → 61,46 % (ΔCER −1,27, CI95 [−2,07; −0,45]) PASS, WER 99,75 → 96,91 %; VIVOS 11,56 → 11,61 %, FLEURS 21,07 →
     21,01 % PASS; `quiet_holdout` 154 cửa sổ: ký tự phát ra 6209 → 404 (−93 %), cửa sổ có chữ 138 → 49 PASS. Từ nước ngoài trong ref khôi
     phục: realworld 1 → 2/65, bóng đá 0 → 1/88.
  3. Đọc: nhãn rỗng dạy được im lặng trên ồn / không phải tiếng Việt (mục tiêu (b) đạt rõ); lời thể thao giúp bóng đá có ý nghĩa nhưng
     nhỏ; video thật không đổi → theo luật đăng ký trước không thay active. Tên nước ngoài không cải thiện (đúng giới hạn ghi trước).

### AI-42 — Triển khai ASR v6 + LM
- T gốc: T1.4 | Owner: claude | Status: DONE (2026-12-21), đã triển khai | user 2026-12-18 "hãy làm" (đề xuất sau AI-40: chỉnh LM cho v6, so với
  v5+LM đang chạy, đạt thì thay).
- **Đăng ký trước (2026-12-18, trước mọi decode v6 + LM):**
  1. Dev: như AI-41 (`lm_dev.py`: 28 val bóng đá + 10 news val, lưới AI-35 80 điểm, beam 16, LM `f521a3cd…`), acoustic = v6 `4d2c35df`,
     chấm `lex(verbalize(·))` (v6 nói số bằng chữ). Luật: CER dev nhỏ nhất trong các cấu hình có WER dev ≤ greedy v6; không có → dừng.
  2. So sánh (1 lần, `evidence/AI-42_2026-12-18/served_compare.py`): đường phục vụ = chính `inference-service/app/worker.asr` (cắt đoạn greedy +
     LM từng đoạn) chạy local CPU; A = v5 `c74f7ede` + `lm_decoder.json` đang chạy (α .5 β 2 partial −1 oov −5), B = v6 + cấu hình dev; chấm
     `lex(verbalize(·))` cả hai. Đạt khi: (a) realworld_v1 CER B ≤ A + 0,5 điểm; (b) bóng đá v3 CER B ≤ A + 1,0 điểm; (c) tốc độ B (realworld +
     bóng đá) TB ≤ 2 s, max ≤ 5 s / đoạn 20 s. Báo thêm: WER, token lẫn chữ + số, CI95 bootstrap ghép cặp.
  3. Đạt → thay: `_archive/asr_ctc_c74f7ede/`, `best.pt` = v6, `lm_decoder.json` = cấu hình dev + `acoustic_checkpoint_sha256` v6, restart
     (image `ai-v3.6-80c71eb` giữ nguyên); parity: container = `worker.asr` local trên 57 đoạn bóng đá v3; contract AI-API v3.7 + REL + e2e SHA.
- **Giới hạn:** realworld_v1/bóng đá v3 dùng nhiều lần; so sánh là không-kém-hơn (non-inferiority), không chứng minh tốt hơn.
- **Kết quả (2026-12-21, VERIFIED-NOW):**
  1. Dev (`lm_dev_report.json`, 80/80; job nền chết ở 30/80 → chạy tiếp từ report, greedy tính lại khớp): chọn α 0,3 · β 2 · partial −1 · oov −5,
     dev CER 47,15 % / WER 73,01 % (greedy v6 49,96 / 85,48).
  2. `served_compare.json` (1 lần) PASS: realworld_v1 CER A 46,24 → B 45,21 % (ΔCER −1,03, CI95 [−4,17; +2,71]); bóng đá v3 60,32 → 59,91 %
     (−0,41, CI95 [−2,88; +2,01]); token lẫn chữ + số 5+3 → 0; B TB 0,60 s, max 2,16 s / đoạn. WER xấu hơn (realworld 68,43 → 70,79 %,
     bóng đá 84,58 → 89,90 %) — không thuộc cổng, ghi nhận. Max 31,5 s của A = lần gọi đầu (khởi động), không tính cho cổng (chỉ B).
  3. Thay: `_archive/asr_ctc_c74f7ede/best.pt` (sha c74f7ede), `asr_ctc/best.pt` = `4d2c35df…`, `lm_decoder.json` α 0,3 + acoustic v6. Docker
     Desktop đã tắt (C: 3,2 GB trống) → khởi động lại, stack tự lên, inference nạp v6 khi khởi động (image `ai-v3.6-80c71eb` giữ nguyên).
     `/health.models` asr_ctc = `4d2c35df…`; CMS `/api/cms/system/health` hiện `4d2c35df`. `parity.json`: container = `worker.asr` local 57/57.
  4. AI-API v3.7 + REL + e2e SHA (`cms_ai_models_live.spec.ts`, chưa chạy vì spec ghi đè ảnh evidence API-0.12.0; kiểm bằng gọi API health).
     `examples/v2_asr.response.json` sinh lại (3 đoạn, có `draft_text`); `inference_openapi.json` không đổi (schema không đổi).

### AI-40 — ASR v6: đọc số thành chữ trong nhãn train
- T gốc: T1.4 | Owner: claude | Status: IN_PROGRESS (2026-12-18) | user 2026-12-18 "Hãy làm A và thực hiện B song song" (A = đề xuất sau khi
  user thử video `Nl7dazc3Blk` trên v5: phụ đề có chữ số lẫn trong từ "T8M", "M1T", "B7Y", "S6U"). Tối đa 1 IN_PROGRESS: ngoại lệ theo lệnh user (AI-41 song song).
- **Nguyên nhân (kiểm 2026-12-18):** nhãn train v5 viết số bằng chữ số trong khi audio đọc thành lời — dòng train có chữ số: FLEURS 699/2994
  (23 %), news 46/81, football_corrected 32/99, nhãn giả bóng đá 108/1743, đời thường 62/2372. Model CTC ký tự không gióng được "53" với
  "năm mươi ba" → chèn chữ số giữa từ.
- **Đăng ký trước train (2026-12-18):** hàm `ai_core/data/vi_numbers.py::verbalize` (quy tắc cố định, có test): `$N` → N ĐÔ LA; `N%` → N PHẦN
  TRĂM; `°` → ĐỘ; nhóm nghìn `1.000.000` → số liền; thập phân `N,N`/`N.N` → A PHẨY B; `-`, `–`, `/`, `:` giữa hai số → dấu cách; chữ dính số
  (`U23`) → tách; `THỨ 1/4` → THỨ NHẤT/TƯ; số còn lại đọc kiểu số đếm (mười/mươi, mốt, tư, lăm, linh, không trăm, nghìn/triệu/tỷ; số có 0
  đầu hoặc > 12 chữ số đọc từng chữ số). Recipe `asr-pseudo-distill-v6` = packet v5 nguyên vẹn (nguồn, tách, lấy mẫu, luật chọn bước v3), chỉ
  khác: (a) mọi nhãn **train** qua `verbalize` (bản gốc giữ ở `transcript_digits`); (b) khởi tạo = active **`c74f7ede`**; (c) chấm val khi
  chọn bước: `verbalize` áp cho CẢ tham chiếu lẫn output (baseline và ứng viên như nhau) — nhãn val/test gốc không đổi, vẫn đóng băng.
  Seed 1337, 4000 bước, eval 500, lr 1e-4.
- **Cổng (chấm 1 lần, greedy cả hai, `gate_score.py` bản AI-40; chuẩn hóa = `lex(verbalize(·))` cho ref và output của cả hai model):**
  (1) **đoạn có số** = mọi đoạn test có chữ số trong ref thuộc realworld_v1 + bóng đá v3 + VIVOS test + FLEURS test: CER v6 < active và cận trên
  CI95 bootstrap ghép cặp (2000, seed 1337) ΔCER < 0; (2) realworld_v1 toàn bộ: CER v6 ≤ active + 0,5 điểm; (3) bóng đá v3 ≤ active + 1,0;
  VIVOS/FLEURS ≤ active + 1,0. Báo thêm (không thuộc cổng): số token lẫn chữ + chữ số trong output trên 4 tập; CER theo `lex` cũ.
- **Giới hạn ghi trước:** realworld_v1 và bóng đá v3 đã dùng nhiều lần (AI-35→AI-39); thêm phép chuẩn hóa vào chấm (khác AI-36..39) — áp
  đều cho cả hai model; số đọc kiểu số đếm có thể khác cách người nói (ngày tháng, tỉ số "2-1" đọc "hai một").
- **Kết quả (2026-12-18, VERIFIED-NOW, chấm 1 lần) — CỔNG PASS, chưa triển khai.** Kernel v1 COMPLETE (T4, 7346 s), chọn bước 4000,
  `baseline_retained:false`, candidate `D:/data_training_ai/asr_pseudo_distill_v6_20261218/candidate/best.pt` sha256
  `4d2c35df0e6ca7bd…` (khớp report). Gate (`evidence/AI-40_2026-12-18/gate_report.json`, greedy, chấm `lex(verbalize(·))`):
  (1) đoạn có số (223: realworld 23, bóng đá 29, FLEURS 171): CER 34,24 → **29,54 %**, ΔCER CI95 [−5,45; −3,92] ✔; (2) realworld_v1
  49,17 → 47,13 % (Δ −2,04, CI95 [−3,59; −0,18]) ✔; (3) bóng đá v3 62,13 → 62,73 (+0,60 ≤ 1) ✔, VIVOS 12,32 → 11,56 ✔, FLEURS 23,65 → 21,07 ✔.
  Token lẫn chữ + số trong output: active 9/4/13/144 → v6 **0/0/0/0**; ký tự số phát ra active 251 → v6 0. CER `lex` cũ (không chuẩn hóa):
  realworld 50,81 → 50,48, bóng đá 63,68 → 64,63, FLEURS 23,95 → 23,81. Giới hạn: bóng đá CI95 [−0,86; +2,17] vẫn chứa > +1; realworld/bóng
  đá dùng nhiều lần. Triển khai cần user duyệt + chỉnh lại LM (AI-41) trên dev cho acoustic v6 (`lm_decoder.json` đang gắn `c74f7ede`).

### AI-41 — Giải mã beam + LM cho ASR active `c74f7ede`
- T gốc: T1.4 | Owner: claude | Status: IN_PROGRESS (2026-12-18) | user 2026-12-18 "Hãy làm A và thực hiện B song song" (B = gắn LM vào v5,
  nới giới hạn tốc độ vì phụ đề xử lý nền: video 5 phút xong ~45 s).
- **Đăng ký trước chấm (2026-12-18):** như AI-35 B, chỉ đổi acoustic = `c74f7ede` và tiêu chí 4. Decoder `ai_core/models/ctc_lm.py`, LM
  `D:/data_training_ai/asr_lm_v1/lm.json` (`f521a3cd…`) giữ nguyên. Chỉnh α/β/partial/oov CHỈ trên dev (28 val bóng đá + 10 news val), lưới
  AI-35 (80 điểm, beam 16), luật: CER_lex dev nhỏ nhất trong các cấu hình có WER_lex dev ≤ greedy; không có → dừng.
- **Cổng (beam+LM vs greedy, cùng `c74f7ede`, chấm 1 lần):** (1) realworld_v1 CER_lex beam < greedy, cận trên CI95 ΔCER < 0, WER_lex beam ≤
  greedy; (2) bóng đá v3 CER_lex và WER_lex beam − greedy ≤ +1,0; (3) VIVOS/FLEURS CER_lex beam − greedy ≤ +1,0; (4) **tốc độ (nới, user
  2026-12-18):** giải mã trung bình ≤ 2,0 s và tối đa ≤ 5,0 s mỗi đoạn 20 s trên realworld_v1 + bóng đá v3, CPU máy local. Ghi nhận: số đo
  AI-35 của `a0e54b66` (TB 1,55/1,26 s, max 3,81/3,80 s) đã biết khi đặt ngưỡng.
- **Đạt → chưa tự triển khai:** cần mốc phụ đề từ đường beam (hiện `ctc_segments` theo greedy) và `transcript_quality` theo độ tin cậy (từ điển
  làm tỉ lệ âm tiết hợp lệ ≈ 1; gateway bỏ tóm tắt khi < 0,7) → báo user cách đổi rồi mới triển khai. Nếu AI-40 thay active, LM chỉnh lại trên dev.
- **Kết quả (2026-12-18, VERIFIED-NOW, chấm 1 lần) — CỔNG PASS, chưa triển khai.** Dev (`lm_dev_report.json`): chọn α 0,5 · β 2 · partial −1 ·
  oov −5 (mép lưới α, lưới giữ nguyên), dev CER 55,03 → 52,23 %, WER 95,18 → 75,73 %; 80 điểm. Test (`lm_test_report.json`, greedy vs beam+LM):
  | test | greedy CER / WER | beam+LM CER / WER | ΔCER CI95 |
  |---|---|---|---|
  | realworld_v1 (47) | 50,81 / 88,07 | **48,23 / 70,96** | [−4,53; −1,08] |
  | bóng đá v3 (57) | 63,68 / 100,89 | 61,30 / 84,86 | [−4,20; −0,45] |
  | VIVOS test (760) | 12,27 / 33,15 | 9,67 / 21,19 | [−2,92; −2,27] |
  | FLEURS test (857) | 23,95 / 53,82 | 21,22 / 39,97 | [−2,97; −2,50] |
  Tốc độ realworld + bóng đá (104 đoạn 20 s): TB 0,82 s, max 1,51 s (cũng dưới ngưỡng cũ 2 s của AI-35). (1)(2)(3)(4) PASS. Lưu ý: VIVOS bị
  thổi phồng (194/760 câu test có trong text LM, như AI-35). Triển khai cần: phụ đề lấy mốc từ đường beam, `transcript_quality` không còn
  đo được bằng tỉ lệ âm tiết hợp lệ → chờ user chọn cách.
- **Triển khai (user 2026-12-18 chọn "Đo trên bản greedy") — VERIFIED-NOW:** code `80c71eb` — inference: cắt đoạn/mốc theo greedy, chữ
  từng đoạn giải mã lại beam + LM, `segments[].draft_text` = greedy (AI-API v3.6); gateway: `Segment.DraftText` (Mongo, không ra API),
  `transcript_quality`/`Summarizable`/digest tin cậy tính trên nháp, CMS lưu dòng không đổi giữ nháp (API 0.18.2, chỉ mô tả). Test: inference
  66 pass, Go toàn bộ pass + vet, CMS/client `tsc` pass. C: còn 189 MB, Docker engine treo → user chọn nén VHDX: Optimize-VHD không giảm
  (38,89 GB) nhưng tắt Docker/WSL trả C: 7,0 GB; stack khởi động lại healthy. Image overlay `video-ai-gateway:ai41-80c71eb`,
  `video-ai-inference:ai-v3.6-80c71eb`; LM `checkpoints/asr_ctc/lm.json` (`f521a3cd…`) + `lm_decoder.json`. Env (hash sắp xếp) gateway =
  bản INT-72 `2053b9e8…`, inference `d6bd130a…` không đổi (`deploy.txt`). Đường phục vụ (`serving_check.json`): realworld_v1 CER 47,85 %,
  bóng đá 61,53 % (< greedy 50,81 / 63,68) PASS, ~0,9 s/đoạn. E2E `vid_dnnrndi7w12e` (video thử `Nl7dazc3Blk`, CLAUDE-QA): job 76 s, 78/78
  đoạn có `draft_text`, quality 0,807. Contract v3.6 + V2 §2.3 + REL HANDOFF_OUT + `examples/v2_asr.response.json` + `inference_openapi.json`.
  Còn: chữ số lẫn trong từ ("T8M") vẫn có → AI-40. Rollback: bỏ `asr_ctc/lm_decoder.json` + restart, hoặc pin `ai-v3.4-5c544f9`/`int72-0aed273`.

### AI-39 — ASR chưng cất v5: v3 + 99 đoạn bóng đá người sửa (AI-38)
- T gốc: T1.4 | Owner: claude | Status: DONE (2026-12-18, cổng PASS, chưa deploy) | user 2026-12-18 "vẫn cứ đẩy lên và training" (sau khi biết export AI-38 là
  AI điền + người sửa, không dùng làm test được). Nhãn loại `human_reviewed_external_asr` / `EXTERNAL_ASR_DRAFT_UNVERIFIED` (như news AI-02;
  công cụ nháp không rõ) — chỉ train; ngoại lệ ASR AI-34 áp dụng (val/test 100 % người, kênh không trùng val/test).
- **Đăng ký trước train (2026-12-18):** recipe `asr-pseudo-distill-v5` = packet v3 nguyên vẹn + nguồn train mới `football_corrected` = 99 đoạn
  "done" của `football_v4_received_thanhlan.json` (sha256 `d7672c92…`), audio WAV 20 s gộp vào `domain_audio.zip` (`domain_audio/fbv4/`), sha256
  từng file; bỏ dòng có ký tự ngoài vocab 135 (đếm). 31 kênh AI-38 không trùng kênh val/test (kiểm bằng assert). Khởi tạo active `a0e54b66`,
  seed 1337, 4000 bước, eval 500, lr 1e-4, batch 4 × accum 4. Lấy mẫu = v3 trừ MLS .05: vivos .2 / fleurs .15 / mls .05 / news .1 / nhãn giả bóng
  đá .2 / nhãn giả đời thường .25 / **football_corrected .05**. Chọn bước = luật v3 (CER gộp news + bóng đá val < active, VIVOS/FLEURS ≤ +1,0).
- **Cổng (= AI-36, chấm 1 lần, greedy, `gate_score.py` bản AI-39):** (1) realworld_v1 CER_lex < active, cận trên CI95 ΔCER < 0; (2) bóng đá v3
  ≤ active + 1,0 điểm; (3) VIVOS/FLEURS ≤ active + 1,0 điểm. Báo thêm (không thuộc cổng): số ký tự sinh ra trên 24 đoạn AI-38 bị "Bỏ" (chữ rác).
- **Giới hạn ghi trước:** bóng đá v3 dùng lần 3 (bằng chứng yếu); 99 đoạn ≈ 33 phút, phần lớn ồn — user nhận xét cải thiện có thể nhỏ;
  nhãn neo chữ máy (công cụ không rõ). `realworld_v1`: user xác nhận 2026-12-18 "kết quả được người kiểm chứng và nghe lại nên không cần thay đổi"
  → giữ nguyên làm test; cờ `machine_text_shown: true` của export AI-35 vẫn ghi là chưa giải thích (cách tạo nháp không xác nhận).
- **Kết quả (2026-12-18, VERIFIED-NOW, chấm 1 lần):** kernel v1 COMPLETE (T4, 7169 s), chọn bước 3000 theo luật v3, `baseline_retained:false`;
  candidate `D:/data_training_ai/asr_pseudo_distill_v5_20261218/candidate/best.pt` sha256 `c74f7edef4636f20d9d41725cdb84c5a618211eb12318a0c8d294f5f8864c98b`
  (khớp report). Cổng (`evidence/AI-39_2026-12-18/gate_report.json`, greedy cả hai) — **PASS**:
  | test | active | v5 | ΔCER (CI95) |
  |---|---|---|---|
  | realworld_v1 (47) | 56,08 | **50,81** | −5,27 (−7,43; −3,10) ✔ |
  | bóng đá v3 (57) | 63,35 | 63,68 | +0,33 (−1,33; +2,28) ✔ ≤ +1,0 |
  | VIVOS test (760) | 12,87 | 12,27 | −0,60 ✔ |
  | FLEURS test (857) | 27,45 | 23,95 | −3,50 ✔ |
  realworld_v1 giảm CER ở cả 6 thể loại. Chẩn đoán phụ (không thuộc cổng, `drop_diag.json`): 24 đoạn AI-38 "Bỏ" — ký tự sinh ra active 292 →
  v5 120 (v5 ít hơn ở 18 đoạn, nhiều hơn ở 3) → không thấy chữ rác như AI-37. **Chưa deploy**: cần user duyệt; deploy theo quy trình AI-34
  (contract + image + parity). Giới hạn: bóng đá v3 lần 3, CI bóng đá vẫn chứa +1 điểm (cổng chỉ xét điểm ước lượng), 99 đoạn nhãn neo chữ máy.
- **Thay active (user 2026-12-18 "đồng ý thay model đang chạy") — VERIFIED-NOW:** image `ai-v3.4-5c544f9` biết sẵn field `block_style`/
  `pos_encoding` → thử nạp checkpoint đã chấm trong container (`All keys matched`) rồi lắp thẳng (không cần bản phục vụ). Cũ chép sang
  `ai-core/checkpoints/_archive/asr_ctc_a0e54b66/` (sha khớp), `asr_ctc/best.pt` = `c74f7ede…`, `docker restart` → healthy, 6 model thật,
  `/health.models` asr_ctc = `c74f7ede…`, image + env hash trước = sau. Parity (`parity.py`, `parity.json`): `/v2/asr` container = decode host
  57/57, CER container 63,68 % = điểm cổng. Contract AI-API v3.5 + REL HANDOFF_OUT + `examples/v2_asr.response.json` (cùng `clip.wav`, gọi trong
  container) + SHA trong `e2e/cms_ai_models_live.spec.ts`. Rollback: chép `_archive/asr_ctc_a0e54b66/best.pt` về + `docker restart`.

### AI-38 — Test ASR bóng đá v4 (người chép) + tái thẩm định ứng viên AI-36/AI-37
- T gốc: T1.4 | Owner: claude | Status: DONE (2026-12-18, test không thành; dữ liệu chuyển AI-39) | user 2026-12-17 "hãy theo hướng bạn đề xuất" (đề xuất sau AI-37: làm test
  bóng đá mới người chép trước khi train tiếp). Lý do: bóng đá v3 = 57 đoạn từ 11 video (1 video 15 đoạn) → CI rộng; đã mở ở AI-36 và AI-37.
- **Đăng ký trước (2026-12-17, trước khi tìm/nghe/giải mã bất kỳ video nào):**
  - Nguồn: YouTube CC BY (kiểm lại giấy phép khi tải), tiếng Việt, nội dung bóng đá có lời nói: bình luận trận (chuyên/phủi/phong trào), bản tin
    và phóng sự thể thao, phân tích/tọa đàm bóng đá. Video 3–60 phút. Kênh LOẠI: pool bóng đá AI-25/28/34 (`football_asr_sources/candidates.json`),
    kênh nhãn giả AI-34 (`phase2_selection.json`) và AI-36 (`selection.json`), 13 kênh `realworld_v1`, nguồn news AI-02.
  - Chọn: 1 video/kênh, ~30 kênh, chọn theo tiêu đề trước khi nghe/giải mã; 4 đoạn × 20 s tại 20/40/60/80 % độ dài (cố định trước).
  - Chép: trang ô trống không chữ máy (như AI-35); người chép chọn "bỏ" cho đoạn không lời / chỉ nhạc / không phải tiếng Việt. HUMAN_VERIFIED chỉ từ
    file export. Đóng băng `football_v4_test.json` (sha256) trước mọi lần chấm. Chỉ test, không bao giờ train/val/tinh chỉnh.
  - Hiệu lực: đủ ≥ 80 đoạn giữ và ≥ 20 kênh → `football_v4` thay bóng đá v3 làm cổng bóng đá cho mọi ứng viên ASR sau này (v3 nghỉ).
- **Tái thẩm định (cổng đăng ký trước, chấm 1 lần, greedy, CER_lex như `gate_score.py`, bootstrap ghép cặp 2000 seed 1337):** ứng viên
  AI-37 `9fe01baa` và AI-36 `1cf37c61` so active `a0e54b66` trên `football_v4`. Một ứng viên ĐẠT khi CER_lex football_v4 ≤ active + 1,0 điểm
  (giống tiêu chí (2) AI-36/37); tiêu chí video thật và VIVOS/FLEURS đã PASS ở AI-36/AI-37, không chấm lại. Cả hai đạt → chọn CER realworld_v1
  thấp hơn (`9fe01baa`). Có ứng viên đạt → đề xuất user triển khai (contract, image, parity như AI-34). Không đạt → active giữ, v5 "im khi ồn".
- **Giới hạn ghi trước:** 2 ứng viên so cùng 1 test (so sánh bội, ngưỡng điểm không phải CI); ứng viên đã được chọn trên video thật nên chỉ tiêu chí
  bóng đá là mới. Ứng viên AI-37 trượt v3 +9,4 điểm do chèn chữ rác trên đoạn ồn — nếu test v4 đạt, ghi rõ rủi ro này khi đề xuất.
- **Thu thập (2026-12-17):** 202 ứng viên / 125 kênh mới → chọn 32 theo tiêu đề, 31 tải được (Q76i5Cal0Gs bị gỡ, không thay) → 124 đoạn
  (`football_v4_selection.json`), trang `build_page.py` (không chữ máy, export cứng `machine_text_shown:false`). Commit `ff7424d`.
- **Nhận export (2026-12-18):** `football_v4_received_thanhlan.json` (sha256 `d7672c92…`), rater "Thanh Lan": done 99 / drop 24 / chưa chọn 1,
  30 kênh. Export ghi **`machine_text_shown: true`** (trang đã bị sửa); user xác nhận 2026-12-18: **"AI điền, người nghe sửa"**. → Nhãn có
  neo chữ máy: không đạt điều kiện test người mù (đăng ký trên + `.claude/CLAUDE.md`); nếu công cụ AI thuộc họ Whisper, test thiên vị đúng các
  ứng viên chưng cất cần thẩm định. **Không đóng băng, không chấm** ứng viên nào. Export lưu làm bằng chứng, không dùng làm target.
  Hệ quả mở: `realworld_v1` (AI-35, rater lannt) cũng có `machine_text_shown: true` → cần user xác nhận cách làm; nếu giống, mức PASS video thật
  của AI-36/AI-37 (−4,4 / −5,1 điểm) có thể bị thổi phồng.

### AI-37 — ASR chưng cất v4: giữ dữ liệu v3, kéo lại bóng đá
- T gốc: T1.4 | Owner: claude | Status: DONE (2026-12-17, âm — cổng (2) bóng đá FAIL; xem Kết quả) | user 2026-12-17 "1 làm hướng 1" (đề xuất sau AI-36: tăng lấy mẫu bóng đá +
  điều kiện val bóng đá). Ngoại lệ nhãn giả ASR AI-34 áp dụng nguyên điều kiện.
- **Đăng ký trước train (2026-12-17):** recipe `asr-pseudo-distill-v4` = packet v3 nguyên vẹn (cùng dòng/nhãn/val, `data_identity` không
  đổi), khởi tạo active `a0e54b66`, vocab 135, seed 1337, 4000 bước, eval mỗi 500, lr 1e-4, batch 4 × accum 4. Lấy mẫu: vivos .15 / fleurs .1 /
  mls .05 / news .1 / nhãn giả bóng đá **.35** (= tỉ lệ v2 tạo ra active) / nhãn giả đời thường .25. Chọn bước: CER gộp (news 10 + bóng đá 28,
  TB CER từng đoạn) thấp nhất trong các bước có CER gộp < active **và CER val bóng đá < active** và VIVOS, FLEURS ≤ active + 1,0 điểm; không
  bước nào → giữ active, âm.
- **Cổng (= AI-36, chấm 1 lần, greedy cả hai, `gate_score.py`):** (1) realworld_v1 CER_lex < active, cận trên CI95 ΔCER < 0; (2) bóng đá v3 CER_lex
  ≤ active + 1,0 điểm; (3) VIVOS/FLEURS ≤ active + 1,0 điểm.
- **Giới hạn ghi trước:** (a) bóng đá v3 đã mở 1 lần ở AI-36 và recipe này đổi VÌ kết quả đó → lần dùng thứ 2, bằng chứng yếu hơn; đạt cổng →
  vẫn đề xuất user nhưng ghi rõ, nên có test bóng đá mới người chép trước khi coi là chắc. (b) Val bóng đá 28 đoạn không bắt được lỗi AI-36
  (val 65,6 → 64,8 % trong khi test +4,1 điểm) → điều kiện val chỉ là chặn phụ; đòn bẩy chính là tỉ lệ lấy mẫu.
- **Kết quả (VERIFIED-NOW 2026-12-17, `coordination/claude/evidence/AI-37_2026-12-17/`):** kernel `asr-pseudo-distill-guarded-v4` T4 7420 s,
  VRAM 1,33 GB; chọn bước 3500 (CER gộp .5791 → .5570, val bóng đá .6555 → .6488, VIVOS .1071, FLEURS .2361), candidate
  `9fe01baa6bd9c7556c36dd8c9d15d536cf56e260bbed55f6a31fe058d8933d7d` lưu `D:/data_training_ai/asr_pseudo_distill_v4_20261217/candidate/`.
  Cổng chấm 1 lần (`gate_report.json`): (1) realworld_v1 CER 56,08 → 50,94 %, WER 96,75 → 86,90 %, ΔCER CI95 [−7,19; −2,81] PASS;
  (2) bóng đá v3 63,35 → **72,74 %** (+9,4 điểm, CI95 [+2,0; +21,4]) **FAIL**; (3) VIVOS 12,87 → 12,10, FLEURS 27,45 → 23,66 PASS.
  → FAIL, không triển khai, active giữ `a0e54b66`. Chẩn đoán sau cổng (`fb_diag.*`, không đổi kết luận): trung vị Δ = 0, 28 đoạn tốt hơn /
  24 tệ hơn; tăng do candidate phát nhiều ký tự rác trên đoạn ồn/khó mà active để trống (1 đoạn ref 10 ký tự: CER 0,70 → 3,30, 38 ký tự);
  bỏ 3 đoạn tệ nhất vẫn +3,0 điểm. Tăng lấy mẫu nhãn giả bóng đá làm test bóng đá TỆ hơn v3 (+4,1) → giả thuyết "thiếu tỉ trọng bóng đá" sai;
  vấn đề là chèn chữ trên audio ồn (nhãn giả chỉ giữ đoạn lời nói rõ → model không học "im khi không chắc").

### AI-36 — ASR chưng cất vòng 2: audio đời thường (tin tức, nói chuyện, vlog, quay màn hình, bài giảng, bình luận)
- T gốc: T1.4 | Owner: claude | Status: DONE (2026-12-17, âm — cổng (2) bóng đá FAIL; xem Kết quả) | user 2026-12-14 "tự nghe hãy bắt đầu train"
  (sau đề xuất "chưng cất vòng 2 trên audio đời thường"). Ngoại lệ nhãn giả ASR AI-34 (`.claude/CLAUDE.md`) áp dụng nguyên điều kiện.
- **Dữ liệu (đăng ký trước khi tải):** ~30 h YouTube CC BY tiếng Việt, 6 thể loại như `realworld_v1`; video 3–60 phút, ≤ 40 phút/kênh;
  LOẠI: 13 kênh `realworld_v1` (test), kênh pool bóng đá AI-25/28/34, kênh news AI-02. Giấy phép kiểm lại khi tải. Lưu Opus 32 kbps mono
  16 kHz ở `E:/tmp/ai36/audio` (D: đầy) → dataset Kaggle riêng `asr-pseudo-audio-v2`.
- **Nhãn giả:** kernel MỚI `asr-pseudo-label-v2` (không push lại v1 — v3/v2 còn cần output v1) = `pseudo_label.py` AI-34 giữ nguyên thầy
  (PhoWhisper-large chép, Whisper large-v3 + VAD kiểm chéo), cửa sổ 20 s và MỌI ngưỡng lọc (không chỉnh theo kết quả); chỉ thêm đọc Opus.
  Nghe kiểm 30 đoạn giữ (seed 3636, chốt trước): sang train khi sai nhiều + không phải lời nói ≤ 6/30.
- **Train (recipe `asr-pseudo-distill-v3`):** khởi tạo active `a0e54b66` (= `84c2d54a`); như v2 (vocab 135, seed 1337, 4000 bước, eval mỗi 500,
  lr 1e-4, batch 4 × accum 4), train = dữ liệu v2 + nhãn giả đời thường; lấy mẫu vivos .2 / fleurs .15 / mls .1 / news .1 / nhãn giả bóng đá .2 /
  nhãn giả đời thường .25. Val (100 % người, như v2): VIVOS 1093, FLEURS 361, MLS 580, news 10, bóng đá 28. Chọn bước: CER gộp (news 10 +
  bóng đá 28) thấp nhất trong các bước có CER gộp đó < active và CER VIVOS, FLEURS ≤ active + 1,0 điểm; không bước nào → giữ active, âm.
- **Cổng (đăng ký 2026-12-14, chấm 1 lần, greedy cả hai):** (1) `realworld_v1` CER_lex ứng viên < active, CI95 bootstrap ghép cặp (2000,
  seed 1337) cận trên ΔCER < 0; (2) bóng đá v3 57 CER_lex ≤ active + 1,0 điểm; (3) VIVOS/FLEURS CER_lex ≤ active + 1,0 điểm.
  Đạt → đề xuất user thay ASR (contract, image, parity như AI-34).
- **Kết quả (2026-12-17) — DONE, âm.** Kernel nhãn giả v2 (UI): 5369 cửa sổ → giữ 2372 = 13,12 h; nghe kiểm (thanhlan) sai nhiều + không
  lời 1/30 → train. Kernel `asr-pseudo-distill-guarded-v3`: chọn bước 3000 (CER gộp val 57,9 → 55,7 %), ứng viên `1cf37c61` (lưu
  `D:/data_training_ai/asr_pseudo_distill_v3_20261215/candidate/`). Chấm 1 lần (`gate_score.py` → `gate_report.json`, greedy cả hai):
  realworld_v1 CER 56,08 → **51,65** (ΔCI95 [−6,02; −2,33]) PASS; bóng đá v3 63,35 → **67,44** (ΔCI95 [−0,19; +10,95]) **FAIL**;
  VIVOS 12,87 → 11,99, FLEURS 27,45 → 23,29 PASS. Cổng FAIL → không triển khai; không nới ngưỡng sau khi thấy kết quả.
  Bằng chứng: `coordination/claude/evidence/AI-36_2026-12-14/`.

### AI-35 — ASR: test "video thật" người chép + giải mã LM cho model chưng cất
- T gốc: T1.4 | Owner: claude | Status: DONE (2026-12-14, âm) — cổng 1–3 PASS, 4 (tốc độ) FAIL → không triển khai; user "đợi AI-36" (không nới ngưỡng); chi tiết `evidence/AI-35_2026-12-14/README.md` | Bằng chứng: `coordination/claude/evidence/AI-35_2026-12-14/`
- Lý do (user 2026-12-14): video upload thật vẫn ra chữ rác dù AI-34 qua cổng. Test hiện có không đại diện: VIVOS (đọc sạch) CER 12,9 %,
  bóng đá 63,4 %, video upload quality 0,63–0,66. User duyệt đề xuất "#2 rồi #1".
- **A — test `realworld_v1` (nhãn người, HUMAN_VERIFIED chỉ từ file export của user):** ~50 đoạn 20 s từ video YouTube CC BY tiếng Việt
  (tin tức, nói chuyện/podcast, vlog, review/quay màn hình, bài giảng, bình luận trực tiếp); ≥ 10 kênh, ≤ 5 đoạn/kênh; kênh KHÔNG thuộc bất kỳ
  tập train/val/test ASR nào trước đây (bóng đá người, nhãn giả AI-34, news AI-02). Trang chép không hiện chữ máy. Đóng băng (sha256) trước khi chấm.
  Không bao giờ dùng để train/tinh chỉnh; chỉ test.
- **B — giải mã:** decoder AI-26 (`ai_core/models/ctc_lm.py`, LM `D:/data_training_ai/asr_lm_v1/lm.json` sha256 `f521a3cd…` giữ nguyên),
  acoustic = active `a0e54b66`. Chỉnh α/β/partial/oov CHỈ trên dev = 28 đoạn val bóng đá (bản người hoàn thiện AI-34) + 10 đoạn news val đóng băng (AI-02).
  Lưới: α ∈ {0.1, 0.2, 0.3, 0.5} × β ∈ {0, 0.5, 1, 2, 3} × partial ∈ {0, −1} × oov ∈ {−5, −10}, beam 16.
  Chọn: CER_lex dev nhỏ nhất trong các cấu hình có WER_lex dev ≤ greedy (AI-26: CER giảm nhưng WER tăng). Không cấu hình nào → dừng, không chấm test.
- **Cổng đăng ký trước (2026-12-14, trước khi có test A và trước mọi decode beam):** beam+LM (cấu hình dev) so với greedy, cùng checkpoint, chấm 1 lần:
  1. `realworld_v1`: CER_lex beam < greedy và CI95 bootstrap ghép cặp (2000, seed 1337) cận trên ΔCER < 0; WER_lex beam ≤ greedy.
  2. Bóng đá v3 (57) : CER_lex và WER_lex beam − greedy ≤ +1,0 điểm.
  3. VIVOS test 760 / FLEURS test 857: CER_lex beam − greedy ≤ +1,0 điểm.
  4. Giải mã ≤ 2 s cho mỗi đoạn 20 s trên CPU máy local.
  Đạt cả 4 → đề xuất user triển khai (image inference + file LM; mốc thời gian phụ đề; `transcript_quality` phải đổi sang độ tin cậy vì từ điển làm
  tỉ lệ âm tiết hợp lệ ~1). Greedy trên `realworld_v1` = số "chất lượng thật" báo cáo cho mọi ứng viên ASR sau này.

### AI-34 — ASR chưng cất từ model thầy (Whisper large-v3, PhoWhisper-large)
- T gốc: T1.4 | Owner: claude | Status: DONE (2026-12-14) — ASR active `a0e54b66` (AI-API v3.4), bóng đá test v3 CER 71,78 → 63,35 %
- Quyết định user 2026-12-10 (sau AI-25…AI-31: thêm dữ liệu đọc chuẩn, LM, 28 đoạn chép tay đều không cải thiện bóng đá, CER ~74%):
  cho phép nhãn giả từ model thầy cho riêng ASR — điều kiện ghi ở `.claude/CLAUDE.md` (test/val 100% người chép; provenance từng nhãn;
  báo cáo ghi rõ chưng cất; thay ASR chỉ qua cổng đăng ký trước).
- Giấy phép thầy (HF, 2026-12-10): `openai/whisper-large-v3` apache-2.0; `vinai/PhoWhisper-large` bsd-3-clause.
- **Pha 1 — đo thầy nguyên bản (không train, không nhãn giả):** cùng tập + cùng hàm chấm (`lm_tune.score`, NFC upper) như AI-30:
  bóng đá v2 59 đoạn (v1 30 + v2 29, 9 kênh giữ riêng), VIVOS test 760, FLEURS test 857. Báo CER/WER + CI95 bootstrap so với active
  `7c497d43`, thời gian chạy/giờ âm thanh, VRAM; ghi kèm avg_logprob / no_speech_prob / compression_ratio từng đoạn để chọn ngưỡng lọc.
  Chạy Kaggle GPU (máy local không có GPU NVIDIA).
- **Pha 2 (chỉ khi thầy đủ tốt, vd CER bóng đá ≲ 20–30%):** thu âm thanh bình luận có giấy phép rõ (CC BY) hoặc dùng nội bộ đề án,
  loại mọi kênh/trận của test; 2 thầy chép; giữ đoạn qua lọc (avg_logprob, no_speech_prob, compression_ratio, 2 thầy lệch < 10–15% CER,
  tốc độ 3–25 ký tự/giây); bắt đầu 50–100 h; manifest `TEACHER_PSEUDO_LABEL` + hash.
- **Pha 3:** train ASR của dự án (giữ bộ ký tự + giải mã; cân nhắc Conformer / tăng kích thước), cổng đăng ký trước trên test người chép.
- **Pha 1 xong (2026-12-10, `evidence/AI-34_2026-12-10/README.md`):** FLEURS thầy ~4–6 % CER vs active 34 %; bóng đá test v3 (57 đoạn,
  bổ sung người chép) PhoWhisper 61 % (trung vị 43 %) vs active 72 %; Whisper large-v3 bịa "SUBSCRIBE…" 38/59 (VAD: 25/59) → PhoWhisper
  là thầy chính, Whisper+VAD kiểm chéo. Lọc chặt giữ 14/57 đoạn bóng đá ở CER 30 % (trung vị 20 %).
- **Pha 2 — user duyệt 2026-12-10 ("duyệt"):** ~30 h âm thanh bóng đá CC BY từ `football_asr_sources/candidates.json`, loại 9 kênh test
  v3, giới hạn giờ/kênh; PhoWhisper chép → cắt đoạn → Whisper+VAD chép lại cùng đoạn → giữ khi max compression_ratio ≤ 2.4, min
  avg_logprob ≥ −1, max no_speech_prob ≤ 0.6, 3–25 ký tự/giây, không câu chào/subscribe ở cả 2 thầy, CER(Pho, Whisper) < 0.15, đoạn 2–30 s.
  Ngưỡng cố định từ hiệu chỉnh pha 1, không chỉnh theo kết quả train.
- **Pha 2 xong (2026-12-11, kernel `asr-pseudo-label-v1` COMPLETE, 5,8 h GPU):** 171 video → 4544 đoạn 20 s → giữ 1896 (41,7 %) =
  **10,45 h** nhãn giả, 82 kênh (kênh lớn nhất 5,7 %), 38/171 video không giữ đoạn nào. Loại: disagree 2570, outro 1182 (Whisper bịa 1027,
  Pho 230), rate 563, logprob 33, compression 13. Đoạn giữ: CER(Pho, Whisper) trung vị 6,6 %. Bản sao nhãn `pl_v1_*.jsonl.gz` (Kaggle chỉ
  giữ output bản mới nhất → không push lại kernel này trước khi audio được chuyển thành dataset). Nghe kiểm 30 đoạn (seed 3434, chốt trước):
  sang pha 3 khi sai nhiều + không phải lời nói ≤ 6/30. **Kết quả (khoatm 2026-12-11, `pl_v1_spot_received_khoatm.json`): đúng 23,
  sai nhẹ 6, sai nhiều 1, không phải lời nói 0 → 1/30, ĐẠT.** Lỗi điển hình: tên riêng (Mourinho→"moreno", Brahim Diaz→"brahim giát"),
  từ đồng âm ("trận hòa"→"trần hoa", "1-0"→"một thông"); 1 đoạn sai nhiều đổi tên CLB/HLV.
- **Pha 3 — user duyệt 2026-12-11 ("duyệt"); công thức đăng ký trước khi viết code/train:** recipe `asr-pseudo-distill-v1`, khởi tạo
  active `7c497d43`, vocab 135 ký tự không đổi (nhãn giả 0 ký tự lạ), seed 1337, 4000 bước, eval mỗi 500, lr 1e-4 (các run 3e-5 trước
  chỉ nhích < 0,5 điểm bóng đá), batch 4 × accum 4. Train: VIVOS/FLEURS/MLS train + 81 đoạn news người duyệt + nhãn giả trừ 4 kênh của
  val bóng đá (1896 − 153 = 1743 đoạn ≈ 9,6 h); lấy mẫu vivos .25 / fleurs .2 / mls .1 / news .1 / nhãn giả .35. Val (100 % người):
  VIVOS 1093, FLEURS 361, MLS 580, news 10 (đóng băng), **bóng đá 28 đoạn người chép** (14 AI-25 + 14 AI-31, 7 video/4 kênh train, không
  kênh test; 14 đoạn active đã từng học → nghiêng về active, thận trọng). Chọn checkpoint: CER val bóng đá thấp nhất trong các bước có
  CER val bóng đá < active và CER val VIVOS, FLEURS, news ≤ active + 1,0 điểm; không bước nào đạt → giữ active, kết quả âm. Sau đó chấm
  test 1 lần theo cổng pha 3 ở trên (bóng đá v3 57 đoạn scorer bỏ dấu câu, CI95; VIVOS/FLEURS ≤ +1,0 điểm).
- **Cổng pha 3 (đăng ký trước, 2026-12-10, trước khi có nhãn giả):** ứng viên thay active `7c497d43` chỉ khi (a) bóng đá test v3
  (57 đoạn, scorer bỏ dấu câu) CER thấp hơn active và CI95 bootstrap ghép cặp (2000, seed 1337) của ΔCER có cận trên < 0; (b) VIVOS test
  và FLEURS test CER không tăng quá +1,0 điểm so với active; (c) chấm đúng 1 lần trên test sau khi chọn checkpoint bằng val
  (không dùng test để chọn). Không đạt → không thay, ghi kết quả âm.
- **Pha 3 kết quả (2026-12-11): ÂM theo luật đăng ký — giữ active, KHÔNG chấm test (football test v3 chưa bị dùng).** Kernel
  `traininghighlight/asr-pseudo-distill-guarded-v1` xong (T4, 2,06 h, VRAM đỉnh 1,32 GB), selected_step 0, baseline_retained.
  CER val: VIVOS 0,1199 → 0,1083, FLEURS 0,3355 → 0,2452, news 0,5809 → 0,3275 (bước 4000, đều tốt hơn) nhưng **bóng đá 28 đoạn
  0,7448 → 1,06** (mọi bước ≥ 1,0) → không bước nào đủ điều kiện. Chẩn đoán trên val (`phase3_val_diag.py/json`, last.pt bước 4000 sha
  `26ed4ecc…`): ứng viên thắng 13/28 đoạn; thua nặng ở 9 đoạn ref < 150 ký tự/20 s — ứng viên chép đúng phần ref rồi chép tiếp lời bình
  phía sau mà **ref val người chép bỏ sót** (bị tính lỗi chèn, CER đến 3,5). Test v3 đã được user chép bổ sung ở pha 1, val thì chưa →
  thước đo val sai thiết kế (lỗi của Claude khi đăng ký công thức). Không đổi kết luận sau khi xem kết quả. Hướng tiếp (chờ user):
  user chép bổ sung 28 ref val như test v3 → đăng ký lại luật chọn với val đã bổ sung, train lại (≈ 2,3 h) → chấm test 1 lần.
  Bằng chứng: `phase3_validation_history.json`, report gốc D:/data_training_ai/asr_pseudo_distill_v1_20261211/output (sha `025b74b3…`).
- **Pha 3 v2 — user duyệt 2026-12-11 ("hãy thực hiện"); đăng ký TRƯỚC khi nhận bản chép bổ sung:** recipe `asr-pseudo-distill-v2` =
  v1 giữ nguyên mọi thứ (dữ liệu train, nhãn giả 1740, seed 1337, 4000 bước, lr 1e-4, tỉ lệ lấy mẫu, val VIVOS/FLEURS/MLS/news, luật chọn
  checkpoint, ngưỡng 1,0 điểm, cổng test pha 3) — CHỈ thay ref 28 đoạn val bóng đá bằng bản user chép bổ sung trên trang
  `build_val_completion_page.py` (ô sửa điền sẵn bản người cũ, không có chữ máy; ref mới = normalize như intake). Đoạn chọn "không nghe
  rõ" bị loại khỏi val; còn < 20 đoạn → dừng, không train. Đoạn chưa chọn mà không sửa → giữ ref cũ. Train lại từ active, chọn bằng val
  mới, rồi chấm test v3 đúng 1 lần (`phase3_score.py`). Ghi nhận: kiểm chẩn đoán trên val v1 đã xem chữ máy của 28 đoạn val (không phải
  test); test v3 chưa bị dùng.
- **Pha 3 v2 kết quả (2026-12-14): CỔNG PASS — ứng viên, CHƯA triển khai (chờ user duyệt).** Bản chép bổ sung khoatm 28/28 (11 sửa,
  17 giữ; sha `e02e1b8f…`), ref TB 191 → 235 ký tự. Kernel `asr-pseudo-distill-guarded-v2` (T4, 1,96 h) chọn **bước 1500** theo val:
  bóng đá 0,7219 → 0,6555, VIVOS 0,1199 → 0,1178, FLEURS 0,3355 → 0,2759, news 0,5809 → 0,3650. Checkpoint `84c2d54a…`
  (D:/data_training_ai/asr_pseudo_distill_v2_20261211/output). Test chấm 1 lần (`phase3_test_report.json`, CER bỏ dấu câu):
  bóng đá v3 57 đoạn **71,78 % → 63,35 %** (ΔCER −8,43 điểm, CI95 [−12,68; −3,94]); VIVOS 12,99 → 12,87 %; FLEURS 33,91 → 27,45 %
  → (a) ✓ (b) ✓ (c) ✓. Lưu ý: WER bóng đá 98,8 → 100,9 % (nhiều chữ chèn/sai một phần chữ; cổng đăng ký theo CER). Model tự train từ
  đầu, một phần nhãn train do model thầy chép (chưng cất: PhoWhisper-large + kiểm bằng Whisper large-v3). Thay active cần: user duyệt →
  AI API contract (model SHA), parity image inference-service, changelog/REL.
- **Thay active (user 2026-12-14 "duyệt hãy cập nhật") — VERIFIED-NOW:** lần 1 lắp thẳng `84c2d54a` → container không khởi động
  (ai_core trong image `ai-v3.3-f6bc07f` không biết field cấu hình `block_style`) → rollback ngay về `7c497d43`, healthy (gián đoạn ~4 phút).
  Sửa: bản phục vụ `a0e54b66` = `84c2d54a` bỏ 2 field ablation mặc định (`block_style='prenorm'`, `pos_encoding='rope'` chỉ MiniGPT dùng),
  81 tensor giống hệt (`phase3_promote.py serving`); thử nạp trong container trước khi lắp. Lắp → healthy, 6 model thật, `/health.models`
  asr_ctc = `a0e54b66…`. Parity (`phase3_promote.py parity`, `phase3_parity.json`): `/v2/asr` container = decode host của `84c2d54a`
  57/57 (chỉ khác khoảng trắng đầu/cuối do API strip), CER container 63,35 % = điểm test. Cũ ở `ai-core/checkpoints/_archive/asr_ctc_7c497d43/`.
  Contract v3.4 + REL HANDOFF_OUT + `examples/v2_asr.response.json` (cùng `clip.wav`, checkpoint cũ tái tạo đúng ví dụ cũ) + SHA trong
  `e2e/cms_ai_models_live.spec.ts`. Việc sau (không chặn): build image mới từ ai_core hiện tại để checkpoint train sau nạp không cần bản phục vụ.
- **Kiểm thử video mới (user 2026-12-14 "hãy tải 1 video 5 phút hoàn toàn mới") — VERIFIED-NOW:** YouTube CC BY `XAIf3GDFPKA` (Bóng Đá 24h,
  U22 VN–Campuchia; kênh/video ngoài toàn bộ 142 kênh/406 video đã dùng), 5 phút đầu → upload CMS API (`newvideo_e2e.py`, video
  `vid_dnk3n732jq6c`, tiêu đề CLAUDE-QA → origin test): job completed 45 s, 98 đoạn phụ đề, transcript_quality 0,665 (< 0,7 → vẫn bị đánh
  dấu kém, không sinh tóm tắt). Cũ vs mới cùng 15 cửa sổ 20 s (`newvideo_old_vs_new.py`, luật transcript_quality của gateway): 0,54 → 0,63,
  số từ 274 → 583 (model cũ bỏ sót nhiều lời). Đọc được vài cụm ("ĐỂ THEO RÕI ĐỘI TUYỀN…"), phần lớn vẫn khó đọc.

### AI-33 — Highlight vòng 10: pretrain Mr.HiSum (dataset công khai)
- T gốc: T1.5 | Owner: claude | Status: BLOCKED (2026-12-07) — pha 1 xong `1eb2520` (kết quả âm); pha 2 chờ nhãn người test 10 + val 5 (như AI-32)
- User 2026-11-17: "hãy tìm kiếm search google các tệp dataset có sẵn để nạp vào kaggle training thay vì thủ công" → tìm Google/Kaggle/HF/GitHub:
  không có dataset highlight tin tức tiếng Việt; chọn Mr.HiSum (CC BY 4.0) 1.000 video. QVHighlights loại (nhãn theo câu truy vấn, CC BY-NC-SA).
- Cổng + quy tắc: `.claude/evaluation_plan.md` §2.1 "Vòng 10" (ghi TRƯỚC khi tải video/chạy model). Nhãn Most Replayed = `WEAK_PUBLIC`, chỉ pha 1.
- Bước: (1) chọn + tải + trích đặc trưng production từng video, xóa mp4 ngay (đĩa D: ~1,3 GB) → (2) dataset Kaggle → (3) chờ nhãn người
  test 10 + val 5 (AI-32) → (4) intake → (5) kernel r10 (pha 1 + 18 run pha 2, sanity) → (6) chọn trên val → (7) test 1 lần → (8) user duyệt.

### AI-32 — Highlight vòng 9: tin tức nhiều kênh, nhãn người
- T gốc: T1.5 | Owner: claude | Status: BLOCKED (2026-11-17) — chờ nhãn người (IN_PROGRESS 2026-11-16 → 2026-11-17); AI-33 dùng chung nhãn test/val
- User 2026-11-16: "Highlight tin tức: gán nhãn thêm video tin tức nhiều kênh, rồi train lại"; chọn chỉ CC BY, 30 train/val + 10 test, test = kênh giữ riêng.
- Cổng + quy tắc chọn video: `.claude/evaluation_plan.md` §2.1 "Vòng 9" (ghi TRƯỚC khi tải video/chạy model). Kho tìm kiếm CC (snapshot, không tải video):
  14 truy vấn chung + 34 truy vấn theo tỉnh → 2.706 video, 843 dài 5–25 phút; kênh chính thức ít (ĐCSVN, HYTV, LSTV, Phú Lợi, Lâm Đồng,
  Nghệ An TV, TH Công Thương, SGGP/SGĐTTC, VTV24, NinhBinhTV, VITV, THVL) — kênh đăng lại VTV/HTV loại. `evidence/AI-32_2026-11-16/`.
- Bước: (1) chọn + tải + kiểm license từng video → (2) feature đường production, đề xuất train / mù test → (3) trang gán nhãn → user gán
  → (4) intake HUMAN_VERIFIED → (5) kernel r9 (sanity, 9 run) → (6) chọn trên val → (7) test 1 lần → (8) user duyệt mới sửa inference.
- Hạn chế biết trước: train chỉ 7 kênh (nguồn CC hiếm); test 10 video → CI rộng; train dùng lại 5 kênh của v1.
- 2026-11-17: bước 1–3 xong. 30 train/val (dcsvn 5, hytv 5, còn lại 4/kênh) + 10 test (sggp 3, vtv24 3, ninhbinh 2, vitv 2; THVL hết video
  chưa dùng) = 541 phút. Feature production: train 54 đoạn đề xuất trên 15/30 video; test mù 0 đề xuất. 2 trang gán nhãn dựng xong
  (`proposals_summary.json`, `prepare_*.log`). Chờ user gán nhãn + export.

### AI-31 — ASR football replay v3 (đăng ký trước 2026-11-11, trước khi train)
- Status: DONE (2026-11-12) — FAIL, không promote (`evidence/AI-31_2026-11-12/README.md`). User chọn "C. Train ngay với 28 đoạn" (chép tay 176 đoạn quá lâu). Kỳ vọng thật: thay đổi nhỏ (bóng đá ~5% mẫu).
- Dữ liệu: gói football replay v1 (VIVOS/FLEURS/MLS + 81 news + 14 bóng đá; val 10 news đóng băng) + 14 đoạn bóng đá mới HUMAN_VERIFIED
  (`received_v1_r2` 7 + `received_v2` 7, chỉ split train, kênh train) → domain train 109; không phụ đề creator, không non-speech.
- Công thức `asr-football-replay-v3` = v2 (1000 bước, eval mỗi 100, lấy mẫu vivos .35/fleurs .25/mls .2/domain .2, seed 1337,
  guard: mọi nguồn val không kém active, tiếng Anh chỉ xét CER; domain val WER+CER tốt hơn). Khởi tạo active `7c497d43`, vocab 136 không đổi.
- Cổng thay ASR (giữ như AI-27/28/30): (1) guard kernel có bước đạt; (2) test bóng đá v2 59 đoạn chấm 1 lần
  (`eval_asr_tests.py … received_v2/intake/approved.json`): CER và WER < active (74,62% / 103,29%), CI95 ΔCER cận trên < 0;
  (3) VIVOS/FLEURS test ≤ active (12,99/34,91; 34,01/70,06). FAIL bất kỳ mục → không thay, không đổi cổng sau khi xem.

### AI-30 — Mở rộng test ASR bóng đá (đăng ký trước 2026-11-09, trước khi có nhãn)
- Status: DONE (2026-11-11) — FAIL, không promote; AI-29 đóng (`evidence/AI-30_2026-11-11/README.md`). Trang `http://127.0.0.1:8892/review_v2/index.html`, đoạn #1–31 (split val: InternShip 2024 Xuân Bách 17, Lê Hiển 8, PHỦI 27 6;
  4 video `3IYKR6FRx_o`, `4VpmnSBcwD8`, `vLB4Dj_V4ss`, `yBXgFoqbh9w`). Kiểm rò rỉ: 0 video trùng dữ liệu train AI-25…AI-29 (kể cả 272 đoạn non-speech).
  Trang không có bản nháp máy (chép thẳng từ audio, §0).
- **Nhãn nhận 2026-11-10 (khóa TRƯỚC khi chấm):** export `received_v2/asr_football_review_v2.json` sha256 `e61abe25…`; intake → `received_v2/intake/approved.json`
  sha256 `dbba6f52…` (36 duyệt: 29 test + 7 kênh train; 83 chờ). Loại #14, #15 (`fb_vLB4Dj_V4ss_00294/00407`, user: "audio câm không có tiếng").
  Test bóng đá v2 = 30 + 29 = **59 đoạn, 9 kênh**. Lệnh chấm: `eval_asr_tests.py <active> <s3 best.pt> <out> received_v2/intake/approved.json`.
- Nhập nhãn: `football_intake.py <export> review_v2 <out>` (strict như v1). Đoạn user ghi "không lời/chỉ nhạc" bị loại khỏi test (không đổi được sau khi chấm).
- Test bóng đá v2 = 30 đoạn hiện tại + mọi đoạn #1–31 được xác nhận. Chấm 1 lần (`eval_asr_tests.py` mở rộng đọc thêm approved v2):
  active `7c497d43` vs AI-29 phiên 3 `2c6b7fab`. Cổng giữ nguyên: CER trung bình + WER < active, CI95 bootstrap ghép cặp ΔCER cận trên < 0;
  VIVOS/FLEURS ≤ active (đã đạt, không chấm lại). Báo kèm (phụ, không quyết định) riêng phần đoạn mới.
- Minh bạch: phiên 3 đã chấm trên 30 đoạn cũ (FAIL do CI). Đây là lần nhìn thứ 2 và CUỐI cho phiên 3; FAIL → đóng AI-29, không thử ứng viên khác trên test v2 khi chưa đăng ký.
  Kỳ vọng thật: Δ ≈ −3 điểm, gấp đôi test thu CI còn ~±7–9 điểm → vẫn có thể FAIL; kết quả nào cũng là câu trả lời đáng tin hơn.
- Ngoài phạm vi: 74 đoạn kênh train review_v1 + 88 đoạn kênh train review_v2 (chỉ dùng train, làm sau nếu user muốn).

### AI-29 — ASR lớn hơn train từ đầu (phiên thử)
- Status: DONE (2026-11-11) — cổng bóng đá FAIL phiên 2, phiên 3 và lần chấm cuối trên test v2 59 đoạn (AI-30), không promote (`evidence/AI-29_2026-11-06/README.md`).
  Phiên 3 (best `2c6b7fab…`): bóng đá 70,43/97,14 < active nhưng CI95 ΔCER [−12,62; +7,64] không < 0; VIVOS 10,40/27,93, FLEURS 19,62/46,07 (đạt).
- **Phiên 3 (user 2026-11-09 "Phiên 3: dạy im lặng", đăng ký trước):** + 272 đoạn không lời nhãn rỗng (63 phút: video đợt 2 user xác nhận không bình luận
  4/6/11/14/19 + nửa sau 5/10/15, và câu `[…]` của creator; video 19 = val 23 đoạn), lấy mẫu 6%; khởi từ best.pt phiên 2 (`04e03ba9…`), 8.000 bước,
  lr 2e-4; Kaggle `asr-scratch-guarded-v3`. Cổng giữ NGUYÊN (bóng đá 30: CER trung bình + WER < active, CI ΔCER < 0; VIVOS/FLEURS ≤ active), chấm 1 lần. Model asr_ctc 384×12×6 (25,58M, vocab 142), không checkpoint khởi đầu; dữ liệu gộp `pack_scratch_v1.py`
  (VIVOS/FLEURS/MLS/FOSD/CV + 389 domain gồm 294 creator; 48.827 mục); `train_asr_scratch.py` (lấy mẫu vivos .25 / fleurs .15 / mls .05 /
  domain .15 / fosd .3 / cv .1; lr 5e-4, batch 8×2, 12.000 bước, đánh giá mỗi 2.000 trên val ≤300/nguồn; chọn theo trung bình WER 5 nguồn tiếng Việt).
- Luật chạy tiếp (đăng ký trước 2026-11-06): chạy phiên 2 (khởi từ last.pt, lịch lr mới) chỉ khi (a) 2 lần đánh giá cuối vẫn giảm và
  (b) WER chọn ≤ 0,85 (active `7c497d43` trên cùng val ≈ 0,72 = trung bình vivos .31 / fleurs .70 / domain .94 / fosd .80 / cv .85).
  Phiên thử KHÔNG chấm test.
- **Phiên 1 (VERIFIED-NOW, Kaggle `asr-scratch-guarded-v1`, 12.763 s):** WER chọn 0,873 → 0,733 → 0,679 → 0,613 → 0,569 → 0,552 (mỗi 2k bước);
  bước 12k: vivos 21,8/7,4, fleurs 56,1/24,6, fosd 58,5/27,5, cv 64,4/28,2, domain 75,1/36,1 (WER/CER %). Luật chạy tiếp ĐẠT.
- **Phiên 2 (đăng ký trước):** khởi từ `last.pt` phiên 1, 12.000 bước, lr 3e-4 (lịch warmup 5% + cosine mới), cùng dữ liệu/lấy mẫu/đánh giá;
  Kaggle `asr-scratch-guarded-v2` (kernel_sources = phiên 1). Sau phiên 2: chọn best theo val, chấm test 1 lần theo cổng thay ASR. Cổng thay ASR (khi xong): như AI-27/28 (bóng đá 30 CER+WER < active, CI ΔCER < 0; VIVOS/FLEURS ≤ active).

### AI-28 — ASR: phụ đề creator duyệt theo kênh (football replay v2)
- Status: DONE (2026-11-06) — không promote (bóng đá không cải thiện). Evidence `evidence/AI-28_2026-11-06/` (tìm, tải, duyệt kênh, quyết định).
- Dữ liệu: 6 kênh đạt (người thật + khớp từng từ): Lam Nguyen POV, Phương Cào XL, thoibao.de, G87, Star Sport, AnyTime Soccer → `creator_segments.py`
  gộp câu liền nhau 3–20 s (đệm 0,15 s), bỏ câu `[âm nhạc]`; `pack_football_v2.py` bỏ đoạn > 30 s (1) và câu rác 1 ký tự (3) → 294 đoạn ~65 phút,
  provenance `CREATOR_SUBTITLE_CHANNEL_VERIFIED`. Không kênh nào thuộc 6 kênh test bóng đá.
- Recipe `asr-football-replay-v2`: football replay v1 packet + 294 đoạn creator (domain train 389, val 10 tin tức), 1000 bước, đánh giá mỗi 100,
  lấy mẫu vivos .35 / fleurs .25 / mls .2 / domain .2; khởi tạo active `7c497d43`; guard: tiếng Anh chỉ xét CER (quyết định user 2026-11-06, AI-27).
- Cổng đăng ký trước (2026-11-06, trước train): (1) guard kernel có bước đạt; (2) test bóng đá 30 đoạn chấm 1 lần: CER và WER < active
  (73,56% / 106,04%), CI95 ΔCER cận trên < 0; (3) VIVOS/FLEURS test chấm tại máy cùng giải mã: ứng viên ≤ active (12,99/34,91; 34,01/70,06).

### AI-27 — ASR: dữ liệu công khai FOSD + Common Voice
- Status: DONE (2026-11-06) — không promote: bóng đá không cải thiện (dữ liệu đọc kịch bản không chuyển sang bình luận); VIVOS/FLEURS tốt hơn; `evidence/AI-27_2026-11-06/`. PhoAudiobook/Bud500/viVoice/GigaSpeech2 loại: lời chép do model (Whisper/Zipformer) tạo → vi phạm §0.
- FOSD: nhãn = file gốc Mendeley `transcriptAll.txt` (bỏ ký hiệu `-N`, `
`, khoảng trắng trước dấu câu), mirror HF chỉ cấp audio, khớp từng từ;
  1 câu lệch (mirror sửa chính tả) bị loại, 355 audio trùng bị loại. Chia theo file val 299 / test 292 / train 24.969 (không có mã người nói).
  CV19 vi: chia chính thức train 2.239 (1 người nói) / val 300 / test 1.088.
- Recipe `asr-public-expand-v1`: 3000 bước, đánh giá mỗi 500, lấy mẫu vivos .25 / fleurs .2 / mls .1 / domain .1 / fosd .25 / cv .1,
  guard không tụt trên mọi nguồn + domain cải thiện; khởi tạo active `7c497d43` (136 ký hiệu + 5 ký tự mới).
- **Sửa cổng (user 2026-11-06 "Tiếng Anh chỉ xét CER", ghi TRƯỚC khi chấm test):** mục (1) xét lại trên validation_history: MiniLibriSpeech chỉ cần
  CER không tụt (WER tiếng Anh > 100% từ đầu, bỏ qua); mọi nguồn tiếng Việt + domain giữ WER+CER không tụt, domain phải cải thiện. Ứng viên =
  bước 3000 (`last.pt` `d624eed5…`, checkpoint duy nhất ngoài khởi tạo). Mục (2)(3) giữ nguyên; VIVOS/FLEURS test chấm tại máy cho cả active và ứng viên
  cùng cách giải mã (worker greedy).
- Cổng đăng ký trước (2026-11-05): (1) guard kernel có bước đạt; (2) test bóng đá 30 đoạn chấm 1 lần: CER và WER < active (73,56% / 106,04%),
  CI95 ΔCER cận trên < 0; (3) VIVOS/FLEURS test ≤ active (34,92/13,00; 70,08/33,93). Đạt → đề xuất user thay ASR.

### AI-26 — ASR: từ điển + mô hình ngôn ngữ khi giải mã
- Status: REVIEW (2026-11-05) — không cải thiện đáng kể trên dev → không chạy test/không triển khai. User hỏi cách nhanh hơn chép tay / "nạp từ điển"; chọn "Từ điển + mô hình ngôn ngữ".
- Việc: CTC prefix beam search + trie âm tiết + n-gram âm tiết tự cài (ai_core), train trên văn bản công khai (Binhvq news train đã có, VIVOS train transcript);
  không train lại ASR, checkpoint `7c497d43` giữ nguyên. Hợp §0 (văn bản công khai = dữ liệu; không model/tokenizer ngoài).
- Tinh chỉnh α/β/beam CHỈ trên dev = 14 đoạn bóng đá train (AI-25) + 200 câu VIVOS train; không chạm test.
- Cổng đăng ký trước (2026-11-05): (1) test bóng đá 30 đoạn chấm 1 lần: CER beam+LM < greedy, CI95 bootstrap ghép cặp ΔCER cận trên < 0;
  (2) VIVOS test 760 câu: CER beam+LM ≤ greedy; (3) thời gian giải mã ≤ 2 s / đoạn 20 s trên CPU.
  Đạt → đề xuất triển khai (worker + file LM + cổng transcript_quality dựa trên độ tin cậy, vì từ điển làm tỉ lệ âm tiết hợp lệ luôn ~1).

### AI-25 — D29-B: ASR bóng đá (football replay v1)
- Status: DONE (2026-11-05) — cổng 3/3 PASS, ACTIVE `7c497d43…` (AI-API v3.2, user "Thay ngay"); rollback `_archive/asr_ctc_8f879867/`. Export `asr_football_review_v1_20261105.json` (sha256 `67b54987…`), intake chặt `football_intake.py`: 44 đạt / 75 chờ.
- Baseline (VERIFIED-NOW, 30 đoạn đánh giá, 6 kênh giữ riêng): active `8f879867` CER 84,47% / WER 138,55% (container = decode trên host, khớp);
  parent133 `d03ef0a9` CER 99,30% / WER 149,97% → KHÔNG dùng làm điểm khởi đầu.
- Công thức `asr-football-replay-v1` (pack `pack_football_v1.py`): như domain-replay v2 (500 bước, seed 1337, lấy mẫu .4/.3/.2/.1, chọn theo guard),
  khởi tạo từ active `8f879867` (93 ký hiệu, nối thêm), domain train = 81 tin tức + 14 bóng đá; domain val = 10 tin tức đóng băng; 30 đoạn bóng đá KHÔNG vào gói.
- Cổng đăng ký trước (2026-11-05, trước khi train): (1) guard trong kernel có bước đạt (VIVOS/FLEURS/MLS/domain val không tụt WER+CER so với active,
  domain cải thiện); (2) test bóng đá 30 đoạn chấm 1 lần tại máy: CER và WER ứng viên < active, CI95 bootstrap ghép cặp của ΔCER (ứng viên − active) cận trên < 0;
  (3) test VIVOS/FLEURS trong báo cáo kernel: ứng viên ≤ active. Đạt cả 3 → đề xuất user thay ASR. Giới hạn: 14 đoạn bóng đá (~1,5% mẫu) → kỳ vọng thay đổi nhỏ.

### AI-24 — D29-A: MiniGPT thích nghi domain bóng đá
- T gốc: T1.6 | Owner: claude | Status: DONE (2026-11-05) — v2 cổng PASS 12/12, ACTIVE `8a62e953…` (AI-API v3.1, user "Thay ngay"); rollback `_archive/minigpt_cf9cfa71/` (`evidence/AI-24_2026-11-05_v2/README.md`)
- Kết quả v2 (VERIFIED-NOW): football sum +0.014/+0.018 (CI>0), title chung không tụt (+0.002/+0.003), lặp/cap-hit trong ngưỡng, thẻ nguồn bịa 209→1 / 392→2.
  Promote = archive `cf9cfa71` vào `ai-core/checkpoints/_archive/`, chép ứng viên, contract SHA + changelog, image inference mới + parity, deploy container.
- **v2 (user 2026-11-04 "Chạy v2, sửa cổng"), đăng ký trước khi train:** thay đổi cổng DUY NHẤT = bỏ "sum sạch > Lead-1" (active cũng không đạt;
  sản phẩm đưa transcript ASR) — "sum noisy > Lead-1" và mọi tiêu chí khác giữ nguyên, ngưỡng không đổi. v1 chấm lại theo cổng v2 vẫn FAIL (title chung).
  Công thức v2: replay tin chung 1:2 (19k bóng đá + 38k chung), chọn checkpoint theo trung bình val title+sum (clean+noisy, `--select-sum`);
  cùng test bóng đá `db367114…`, cùng shard, cùng init `cf9cfa71`. Kaggle `ai-core-minigpt-football-v2` + dataset `minigpt-football-v2`.
- Kết quả v1 (VERIFIED-NOW): football sum noisy PASS (+0.015, CI>0), clean +0.017 nhưng < Lead-1 0.163 (active cũng dưới); title chung tụt 0.017/0.026;
  lặp/cap-hit giảm; thẻ nguồn bịa 209→0 (bóng đá), 392→1 (chung). Ứng viên `48621926…` lưu D:, không active.
- Quyết định D29 (user 2026-11-03, "làm bước tiếp theo training tóm tắt cải thiện cho domain bóng đá" + chọn "A ngay, B khi có audio", "Claude tìm nguồn CC"):
  mở lại D23 riêng domain bóng đá; guard không nới. Ghi vào PROJECT_STATUS ở release kế.
- Dữ liệu: Binhvq News (`category == "Thể thao"` + từ khóa bóng đá ở tiêu đề/sapo); target = tiêu đề/sapo biên tập báo (không pseudo-label, không nhãn Claude).
  Test bóng đá 1000 bài đóng băng từ file test chính thức, tách khỏi test1000 chung; dedup body như T1.6c. Train: shard train HF + replay tin chung 1:1.
- Cổng đăng ký trước (chấm test 1 lần, sau khi chọn checkpoint chỉ bằng val):
  (chốt trước khi train; code `ai-core/ai_core/scripts/compare_football_candidate.py`; format chính `sum` = format sản phẩm dùng cho tóm tắt)
  1. Test bóng đá `sum`: ROUGE-L ứng viên > Lead-1 và > `cf9cfa71`, CI95 paired Δ(ứng viên − cf9cfa71) cận dưới > 0 (clean và ASR-noisy).
  2. Test1000 chung `sum`+`title` và test bóng đá `title`: ROUGE-L ứng viên ≥ `cf9cfa71` − 0.005 (clean và noisy).
  3. `sum` clean cả hai tập: tỉ lệ trigram lặp và cap-hit (thiếu EOS) ≤ `cf9cfa71` + 0.01.
  Target: bóc thẻ nguồn đầu sapo ("(VTC News) -", "TPO -"; ~24% bài) ở mọi tập — nguồn gốc lỗi active bịa "(Dân Việt) - …".
  Test bóng đá đóng băng 2026-11-03 trước train: 1000 bài, sha1 `db367114…`, sha256 `968f8c95…` (`D:/data_training_ai/minigpt_football_v1/football_test.json`).
  Train: shard `train-00001` (sha256 `a476229f…`, active chưa thấy), 20k bài bóng đá → 95/5 + replay chung 1:1; khởi từ `cf9cfa71`; Kaggle `ai-core-minigpt-football-v1`.
  Đạt cả 3 → đề xuất user thay checkpoint (image inference mới + parity). Human ≥3/5 (3 người, 30 tóm tắt) vẫn mở — không thay bằng điểm tự động.
- Giới hạn biết trước: video bóng đá thật bị chặn ở ASR (transcript_quality 0.5–0.6, API 0.10.0 không tóm tắt) → lợi ích thấy được trên sản phẩm cần AI-25.

### AI-23 — D24 bước 3: inference-service chỉ tính toán hoàn toàn
- T gốc: T1.8 | Owner: claude | Status: DONE (release #7, 2026-11-02); triển khai xong (RE:HC-19, Codex INT-57, VERIFIED-NOW Claude: container `ai-v3.0-48735ff`, 0 env MinIO/Milvus, /health 6 model `stub_mode=false` `dependencies={}`)
- Depends on: AI-15 (release #6) | RE:HC-17 (Codex INT-55: gateway/ingest production không gọi `/v1/vision|asr|search|recommendation`)
- Việc: xóa 4 route + code MinIO/Milvus (`visual_index.py`, `index_frames.py`, dependency probe, lifespan warmup), bỏ `minio`/`pymilvus`;
  giữ `/v1/highlight`, `/v1/completions`, `/health`, `/v2/*`; contract AI-API v3.0 (xóa path = major); test compat cập nhật đúng danh sách path bị xóa;
  image mới + parity; HC cho Codex (bỏ env MILVUS/MINIO của service inference, đổi tag).
- Evidence (VERIFIED-NOW 2026-11-02, `coordination/claude/evidence/AI-23_2026-11-02/`): inference 64/6 (compat v1.2+v1.3+v1.5 + test
  `test_v3_removed_v1_storage_paths_and_clients`, `test_v3_removals_were_deprecated_first`); image `video-ai-inference:ai-v3.0-48735ff` (id `f62671e7…`) chạy không mạng compose,
  không env MinIO/Milvus: /health 6 model `dependencies={}`, smoke 6/6 + 401, 4 path cũ 404, `minio`/`pymilvus` không có trong image; parity PASS
  (101 file, 6 checkpoint, highlight 4 video lệch 0.0). Examples v1 (vision/asr/search/recommendation) xóa; examples còn lại sinh lại (lệch float ≤1e-6, torch 2.15).
  Ghi chú: 6 script lịch sử `dist/kaggle/*` (ASR D23 đã dừng, VRAM AI-04) gọi API Python v1 cũ → chỉ chạy ở master `479f5d5`.
- Commits: 7c66916, 48735ff, (commit này)

### AI-22 — HO-04: image AI hiện hành chạy trong Docker + bằng chứng parity
- T gốc: T1.8 | Owner: claude | Status: DONE (2026-11-02) — Codex đã triển khai (RE:HC-16, master `97687de`); container đang chạy `ai-v1.4-62b7e05`
- Depends on: HO-04 (Codex 2026-10-30) | user 2026-11-02 chọn runtime chính thức = container Docker (thay tiến trình host :8001)
- Hiện trạng: container `video-ai-inference-service-1` chạy image cũ `ai-v2-478052e` (trước AI-19/recipe) nhưng mount checkpoint
  `E:/traning_ai/ai-core/checkpoints` (vòng 8 ×10) → checkpoint mới + code cũ.
- Việc: build `video-ai-inference:ai-v1.4-<commit>` từ HEAD (label revision) → container thử cổng 18001 (checkpoint `:ro`) →
  /health 6 model + smoke + SHA checkpoint = contract §1 + đầu ra highlight trùng tiến trình host → HC-16 (Codex đổi tag compose; Claude không sửa compose, không `compose up`).
- Evidence (VERIFIED-NOW 2026-11-02, `coordination/claude/evidence/AI-22_2026-11-02/`): image `video-ai-inference:ai-v1.4-62b7e05`
  (id `53e24af8…`, revision `62b7e05`, torch 2.15.0+cpu); container thử 18001: /health 6 model, smoke 9/9 + 401; `parity.py` PASS
  (103 file nguồn = git sau chuẩn hóa CRLF, checkpoint = §1, highlight 2 tin tức + 2 hiệp bóng đá lệch 0.0, clip trùng). Suite inference 81/10.
  Container thử + key tạm đã gỡ. Ghi chú: Dockerfile chưa pin torch → Codex không build lại, dùng tag. Git Bash: `MSYS_NO_PATHCONV=1` khi `docker run -e /srv/...`.
- Commits: ca78b77, (commit này)

### AI-21 — Xác nhận vòng 8 ×10 trên test tin tức độc lập
- T gốc: T1.5 | Owner: claude | Status: REVIEW (2026-10-30) — quy tắc đạt (tin tức +0.097, bóng đá −0.008) nhưng CI [−0.05, +0.24], dưới mốc đoán-bừa; chờ user
- Depends on: AI-20 (×10 thỏa mọi ngưỡng riêng lẻ nhưng không được chọn theo quy tắc cũ) | user chọn hướng 1 (2026-10-30)
- Quy tắc đăng ký trước: `.claude/evaluation_plan.md` §2.1 "Xác nhận vòng 8 ×10". Ứng viên cố định; nhãn test mù; test tin tức chấm 1 lần.
- Việc: tìm + tải 6–10 video CC BY kênh mới (yt-dlp, giữ provenance/SHA) → feature đường production → trang gán nhãn MÙ → user gán → intake → chấm.
- Evidence (VERIFIED-NOW 2026-10-30, `coordination/claude/evidence/AI-21_2026-10-30/`): test tin tức vòng 7 0.024 / ×10 0.121 (mốc đoán-bừa 0.281);
  kênh mới ×10 0.0; bóng đá 0.3298 → 0.3222; bootstrap CI95 Δ [−0.053, +0.238]. Quy tắc → chuyển; hiệu quả chưa vững.
- Kích hoạt (VERIFIED-NOW 2026-10-30, user chọn "kích hoạt theo quy tắc"): vòng 7 sao lưu `_archive/highlight_fusion_round7_550909de/`; luật clip chọn trên val
  (nối ≤1 s, bỏ <3 s; test 0.3246); validate 6/6; :8001 PID 19220 smoke 9/9; contract §1 SHA `5aecd5c4…`; dataset Kaggle worker version mới ready.
- Commits: ad79d0d, 10a38d3, f95da24, b56a824, c27e21f, (kích hoạt: commit này)

### AI-20 — Fusion vòng 8: bóng đá + tin tức có nhãn người
- T gốc: T1.5 | Owner: claude | Status: DONE (2026-10-30) — theo quy tắc đăng ký: GIỮ vòng 7 (thắng ×1 trượt gap 0.224 > 0.1706)
- Depends on: AI-19 (nhãn tin tức) | Blocks: —
- Quy tắc: đăng ký trước `.claude/evaluation_plan.md` §2.1 "Vòng 8". Kernel mới `traininghighlight/ai-core-fusion-r8`; dataset private `traininghighlight/highlight-news-v1`
  (chỉ đặc trưng + nhãn, không có video).
- Acceptance: 3 biến thể × 3 seed; chấm local; quyết bằng val; test bóng đá sau quyết; đạt → đề xuất kích hoạt.
- Evidence (VERIFIED-NOW 2026-10-30, `coordination/claude/evidence/AI-20_2026-10-30/`): vòng 7 tin tức val 0.185 (dưới đoán-bừa 0.22);
  ×1 bóng đá 0.3126 / tin tức 0.511 / gap 0.224 (trượt) / test 0.3267; ×10 bóng đá 0.3228 / tin tức 0.376 / gap 0.133 (thỏa riêng, nhưng không được chọn theo quy tắc);
  ×30 0.306 / 0.192. Val loss đáy step 300–1500 rồi +48–65% mọi run. τ chung không hợp tin tức. Val tin tức 3 video, 1 cùng kênh với train.
- Commits: da5a55e, 8984b7b, b2f05a2, (kết quả: commit này) | Checkpoint: giữ vòng 7; đề xuất thu thêm tin tức làm val/test độc lập rồi xác nhận ×10

### AI-19 — Highlight: sửa đặc trưng vision + dữ liệu tin tức có nhãn người
- T gốc: T1.5 | Owner: claude | Status: DONE (2026-10-30) — (a) fix vision; (b) nhãn tin tức khoatm 10/10 video HUMAN_VERIFIED, intake với gộp đoạn chồng (`coordination/claude/evidence/AI-20_2026-10-30/news_intake_report.json`)
- Depends on: AI-18 (vòng 7 active); quyết định user 2026-10-29 | Blocks: vòng 8 (cần file nhãn HUMAN_VERIFIED)
- (a) DONE 2026-10-29 (1b5e211): `embeddings_256` = backbone Siamese (đặc trưng Fusion đã train; trước là ViT phân loại, cosine 0.03–0.13);
  `tests/test_feature_parity.py` khóa với checkpoint thật; :8001 PID 30580 smoke 9/9; REL cho Codex (video cũ cần chạy lại highlight).
- (b) Quyết định user (2026-10-29): dùng 10 video tin tức GỐC `D:/data_training_ai/minigpt_real_video_20261015/raw/youtube` cho train highlight;
  30 đoạn `evaluation/` (tập chấm MiniGPT) giữ nguyên, không dùng. Sau khi dùng, 10 nguồn này KHÔNG được làm test highlight.
  Nhãn: AI đề xuất (CLAUDE_PROPOSED) → user sửa/duyệt trên `label_news.html` → export HUMAN_VERIFIED → intake → vòng 8.
- Evidence: — | Commits: — | Checkpoint: —

### AI-18 — Fusion vòng 7: giảm overfit (learning rate / weight decay / lịch ngắn)
- T gốc: T1.5 | Owner: claude | Status: REVIEW (2026-10-29) — đạt cả 3 điều kiện; **ACTIVE** trên :8001 (user ra lệnh); recipe τ 0.51, bỏ clip < 3 s, video < 120 s không clip; vòng 6 lưu `_archive/highlight_fusion_round6_9b59a7b0/`
- Depends on: AI-17 (vòng 6 active; val loss đáy step 500–1100 rồi tăng) | Blocks: —
- Quy tắc: đăng ký trước `.claude/evaluation_plan.md` §2.1 "Vòng 7". Kernel mới `traininghighlight/ai-core-fusion-r7` (giữ output vòng 6).
- Acceptance: sweep 4 biến thể + (nếu thắng mốc) 3 seed; chấm local; quyết bằng val + gap + val loss; test 1 lần sau quyết; đạt → đề xuất kích hoạt.
- Evidence (VERIFIED-NOW 2026-10-29, `coordination/claude/evidence/AI-18_2026-10-29/`): thắng wd 0.3; ensemble val 0.3151 / gap 0.1606 / val loss 1.1477 → ĐẠT;
  test 0.3298 (vòng 6 0.3280). LR 1e-4 hoặc 1500 step: hết overfit theo val loss (+2–6%) nhưng F1 thấp hơn.
- Commits: 265bc16, f971166, 8e6b014, (kết quả: commit này) | Checkpoint: chờ quyết kích hoạt

### AI-17 — Fusion vòng 6: giảm overfit (chuẩn hóa theo video + augment)
- T gốc: T1.5 | Owner: claude | Status: REVIEW (2026-10-29) — vòng 6 đạt quy tắc; **ACTIVE** trên :8001 (user ra lệnh), chờ release
- Kích hoạt (VERIFIED-NOW 2026-10-29): vòng 5 sao lưu `ai-core/checkpoints/_archive/highlight_fusion_round5_34199b68/`; validate 6/6; :8001 PID 27064 smoke 9/9;
  contract §1 SHA `9b59a7b0…`; dataset Kaggle worker version mới ready (dry-run nạp đủ 6, feature_norm). Giới hạn: video < ~2 phút ngoài phân bố train.
- Depends on: AI-16 (đo overfit: train 0.480 / val 0.275 / test 0.263) | Blocks: —
- Quy tắc chọn: đăng ký trước trong `.claude/evaluation_plan.md` §2.1 (vòng 6). Kernel Kaggle MỚI (không ghi đè output vòng 5).
- Acceptance: 4 biến thể sweep + 3 seed trên Kaggle; chấm local quy trình DoD; quyết bằng val + gap; test báo cáo 1 lần; nếu đạt → đề xuất kích hoạt (user duyệt).
- Evidence (VERIFIED-NOW 2026-10-29, `coordination/claude/evidence/AI-17_2026-10-29/`): thắng n1_a1 (chuẩn hóa + augment); ensemble val 0.3053 (≥0.2750),
  gap train−val 0.1692 (<0.205) → ĐẠT; test 0.3280 (vòng 5: 0.2632). Service path 0.3281; luật clip chọn trên val (bỏ < 5 s) → test 0.3334.
  Đường cong: val loss đáy ở step 500–1100 rồi tăng 22–136% mọi run (overfit sau ~1/4 lịch) — ghi cho vòng sau. ai-core 319 passed; inference 78/10.
- Commits: 8ca8336 (đăng ký), 8f028d2 (code+kernel), 10a2417 (val-loss monitor), f08e842 (zip), d8a8bac (kết quả), 45d9320 (ứng viên) | Checkpoint:
  ```
  Lane: claude
  Changed: ai-core/ai_core/{config.py,training/trainer.py,training/datasets/highlight_dataset.py}, tests (norm/aug, trainer val loss), inference-service/app/worker.py (feature_norm), dist/kaggle/kernel-fusion-r6, evaluation_plan §2.1, evidence AI-17
  Verified: ai-core 319; inference 78/10; round 6 val 0.3053 / gap 0.169 / test 0.3280; service path 0.3281
  Contract touched: no (chưa kích hoạt; kích hoạt = đổi SHA highlight + release)
  Next safe task: user duyệt kích hoạt vòng 6
  ```

### AI-16 — Highlight: checkpoint đúng vòng DoD + hậu xử lý như lúc chấm + luật clip
- T gốc: T1.5 / T1.8 | Owner: claude | Status: REVIEW (2026-10-29) — B/A/C xong; **vòng 5 ACTIVE** trên :8001 (user: "hãy kích hoạt models training mới nhất"); chờ release
- Kích hoạt (VERIFIED-NOW 2026-10-29): sao lưu vòng 3 → `ai-core/checkpoints/_archive/highlight_fusion_round3_becbd378/`; 4 file vòng 5 vào `highlight_fusion/`
  (SHA khớp ứng viên); validate_artifacts 6/6; :8001 restart PID 14896, smoke 9/9 (`smoke_8001_round5_active.log`); contract §1 SHA `34199b68…`;
  dataset Kaggle worker version mới (ensemble + code) ready, kernel dry-run nạp đủ 6. ASR 02c / MiniGPT 03c KHÔNG kích hoạt (trượt guard/cổng).
- Depends on: user 2026-10-29 (B trước, rồi A + C) | Blocks: HC cho Codex (ngưỡng CMS, FFmpeg cắt chính xác)
- Bối cảnh: DoD T1.5 đạt với gộp 3 seed + làm mượt k=9 + τ=0.51 (`docs/T1.5_bao_cao.md` §6g), nhưng service chạy 1 checkpoint, không làm mượt, ngưỡng cứng 75;
  `best.pt` active = d256/p0.3 seed 1337 (val F1 0.199 step 1300) trong khi vòng 5 chốt d128/p0.3.
- Việc: (B) chỉ đọc — xác định checkpoint active thuộc vòng nào, checkpoint vòng 5 còn không, SHA; (A) hậu xử lý đúng cấu hình đã chấm;
  (C) độ dài clip tối thiểu/tối đa, nối khe ngắn, biên theo câu ASR. Đổi checkpoint active = bump contract + release (user duyệt).
- Acceptance: báo cáo B có bằng chứng; A/C có test + đo trên tập test đã khóa (không chọn tham số bằng test); contract cập nhật; suite + smoke PASS.
- Evidence (VERIFIED-NOW 2026-10-29, `coordination/claude/evidence/AI-16_2026-10-29/`): active = vòng 3 (DoD không đạt); service path tái hiện vòng 5
  test F1 0.2628 (DoD 0.2632); ngưỡng 75 cùng model 0.168; luật clip chọn trên val (gap 5/min 3) test F1 0.2624, clip < 3 s 97 → 0;
  inference 77/10; :8001 restart PID 23292 smoke 9/9, highlight example SAME (active chưa đổi). Ứng viên `D:/tmp/ai16_20261029/candidate/highlight_fusion/`.
- Commits: b26110b (task), 449bfd4 (B), b7ca117 (A+C code/test/evidence), (contract/HC-14: commit này) | Checkpoint:
  ```
  Lane: claude
  Changed: inference-service/app/{registry,worker,services,schemas}.py, tests/{test_highlight_recipe (mới),test_worker}.py; api/{AI_API_CONTRACT.md,inference_openapi.json}; HANDOFF_OUT (HC-14); evidence AI-16
  Verified: inference 77/10; recipe == eval pipeline; service F1 0.2628 on locked test; smoke :8001 9/9, active highlight unchanged
  Contract touched: yes (v1.4-rc1 DRAFT: asr_segments tùy chọn; đổi checkpoint chờ duyệt)
  Next safe task: user duyệt kích hoạt vòng 5 → contract §1 + release; Kaggle dataset rebuild
  ```

### AI-15 — D24 bước 2: AI-API v2.0 — inference-service chỉ tính toán, Backend sở hữu dữ liệu
- T gốc: T1.8 | Owner: claude | Status: DONE (release #6, 2026-11-02) — bước 2 released; bước 3 ⇐ RE:HC-17; phần AI 2026-10-29 (contract v2.0 DRAFT, endpoint thật, HC-13)
- Depends on: AI-14 (worker thuần) | Blocks: gỡ minio/pymilvus khỏi inference-service (sau khi Codex E2E PASS); INT-xx phía Codex
- Việc (phía AI): contract v2.0 DRAFT (vision trả thêm `siamese_vectors`, không ghi MinIO/Milvus; search nhận ảnh → vector 128; ASR nhận bytes audio multipart,
  chia đoạn; recommendation encode → vector 128 khớp Two-Tower; highlight/completions giữ nguyên) + `inference_openapi.json` + examples thật + error codes
  + bảng di chuyển v1.3→v2.0; hiện thực endpoint v2 thuần (qua worker AI-14), v1.3 không vỡ; HC cho Codex (Milvus Go, MinIO thumbnail, audio bytes,
  ingest gọi API mới, recommendation tra Milvus, migrate 280 vector, xóa video đồng bộ, E2E). Sau Codex E2E PASS: release → gỡ minio/pymilvus, v1.3 DEPRECATED.
- Acceptance (phần AI): endpoint v2 không import/gọi MinIO/Milvus (test khóa); suite inference + compat v1.2 PASS; smoke v1.3 6/6 + v2 thật trên :8001; contract v2.0 DRAFT + REL + HC.
- Evidence (VERIFIED-NOW 2026-10-29, `coordination/claude/evidence/AI-15_2026-10-29/`): inference 71 passed / 10 skipped (compat v1.2 + v1.3);
  smoke :8001 9/9 (v1 6/6 + 401, v2 3/3 trùng v1 trên media thật; reco v2 503 MODEL_NOT_READY); OpenAPI chỉ thêm; Milvus đo 411 vector / 49 video.
  Còn lại (sau RE:HC-13): release → /v2 API_READY, /v1 media/search/reco DEPRECATED → gỡ minio/pymilvus + Milvus khỏi lifespan.
- Cutover bước 2 (VERIFIED-NOW 2026-11-02): RE:HC-13 E2E PASS (Codex INT-28/29). `main.py` 4 route `/v1` `deprecated=True`; test
  `test_v1_paths_replaced_by_v2_are_deprecated_in_openapi`; inference 82/10 (compat v1.2 + v1.3); OpenAPI diff = 4 dòng `deprecated`;
  contract v1.5 + v2.0 API_READY (reco v2 vẫn DRAFT); REL + HC-17 (gateway `ai_client.go` vẫn còn client `/v1` → chưa gỡ được).
  Khi release: build image mới tại commit release + chạy `evidence/AI-22_2026-11-02/parity.py` lại, cập nhật tag trong HC-16.
- Commits: bfa4a40 (task), e307bf2 (code), deecc45 (smoke/examples/openapi), (contract/HC-13: commit này) | Checkpoint:
  ```
  Lane: claude
  Changed: inference-service/app/{v2 (mới),schemas,main,services,worker}.py, tests/{test_v2 (mới),test_live_smoke,test_contract_compat,test_worker}.py, README;
           coordination/claude/api/{AI_API_CONTRACT_V2.md (mới),AI_API_CONTRACT.md,inference_openapi.json,inference_openapi_v1.3.json,examples/v2_*}; HANDOFF_OUT (REL + HC-13); plan 01 (1 dòng D24)
  Verified: inference 71/10; smoke :8001 9/9 (v1 + v2 thật); openapi additive
  Contract touched: yes (AI-API v2.0 DRAFT thêm /v2; v1.3 không đổi)
  Next safe task: chờ RE:HC-13; song song AI-12 khi có dữ liệu INT-15
  ```

### AI-14 — D24 bước 1: tách facade/worker trong inference-service
- T gốc: T1.8 | Owner: claude | Status: REVIEW (2026-10-29) — đạt Acceptance trên `claude/ai-core`, chờ release; kernel Kaggle dựng + dry-run local, chưa push (chờ user)
- Depends on: D24 (user 2026-10-29: AI service chỉ tính toán, backend sở hữu dữ liệu; làm tuần tự bước 1 → bước 2) | Blocks: AI-15 (bước 2, contract v2.0)
- Việc: `app/worker.py` = lớp worker thuần (6 model; nhận ảnh bytes / PCM bytes / vector / text → nhãn / vector / text; không import minio/pymilvus);
  facade (`main.py`, `services.py`, `visual_index.py`) giữ nguyên 7 endpoint, Bearer, validation, error code và toàn bộ I/O MinIO/Milvus.
  `MODEL_WORKER_URL` trống = worker cùng tiến trình (mặc định, y hệt hiện nay); có URL = facade gọi worker HTTP nội bộ, Bearer riêng `MODEL_WORKER_KEY`
  (không commit; cấm `sk-local-dev-key`). Kernel Kaggle `dist/kaggle/kernel-model-worker/` (worker GPU + cloudflared quick tunnel, không dữ liệu người dùng).
- Acceptance: ai-core suite + inference suite (gồm `test_contract_compat.py`) PASS; unit test worker không cần Milvus/MinIO; smoke :8001 6/6 + 401 (worker in-process);
  1 smoke worker từ xa (process local khác cổng hoặc Kaggle) cùng schema; contract giữ v1.3 (chỉ thêm ghi chú kiến trúc).
- Evidence (VERIFIED-NOW 2026-10-29, `coordination/claude/evidence/AI-14_2026-10-29/`): inference 63 passed / 7 skipped (baseline 55/7, +8 test worker);
  ai-core 314 passed; OpenAPI == `inference_openapi.json` v1.3; smoke :8001 in-process 6/6 + 401, response trùng examples công bố (trừ search do Milvus có thêm vid_ai11probe);
  smoke worker từ xa (worker :8002 + facade :8001 `MODEL_WORKER_URL`) 6/6 + 401, response trùng in-process, health chỉ thêm `model_worker`;
  worker chết → 503 + `model_worker: unavailable`, không degraded; :8001 khôi phục in-process (PID 16292) 6/6; kernel Kaggle dry-run local OK.
- Kaggle (user 2026-10-29: chỉ upload dataset): `traininghighlight/ai-model-worker-v1` private, status ready (manifest SHA = contract §1; Kaggle tự giải nén zip).
  Version 2 (2026-10-29, sau AI-15): code worker mới (`inference_service.zip` 8b098b0d…), checkpoint không đổi. Kernel thêm kiểm GPU fail-fast + log nvidia-smi 10 phút (tham khảo video user gửi, 8d1e0e8).
  Kernel `traininghighlight/ai-model-worker` **chưa push** — push = mở phiên GPU; user tự Run khi cần.
- Commits: 7465f2b (task), 8086067 (code + test), 178d9fe (docs/evidence) | Checkpoint:
  ```
  Lane: claude
  Changed: inference-service/app/{worker,worker_client,worker_app}.py (mới), {services,visual_index,main,config}.py, tests/{test_worker (mới),test_health_status,test_visual_search}.py, README, .env.example; dist/kaggle/kernel-model-worker/**; contract §1d/§2.7/changelog (v1.3 không đổi)
  Verified: inference 63/7; ai-core 314; openapi identical; smoke in-process 6/6+401; smoke remote worker 6/6+401 (same responses)
  Contract touched: no (AI-API v1.3; chỉ ghi chú kiến trúc + key dependencies.model_worker ở chế độ remote)
  Next safe task: AI-15 (D24 bước 2, contract v2.0 DRAFT)
  ```

### AI-13 — Recommendation inference: không metadata giả + recommendation_mode (D18 mục 6–7)
- T gốc: T1.7 / T1.8 | Owner: claude | Status: DONE (2026-10-26)
- Depends on: D18 | Blocks: Codex hydrate metadata thật (đề xuất INT-12)
- Việc: `/v1/recommendation/completions` chỉ trả `video_id` + `score` thật; `title`/`thumbnail_url` → `null` (không dựng `Video <id>` / `https://storage.local/...`),
  kể cả stub; thêm `recommendation_mode` ("personalized" khi vector thật, "stub" khi FORCE_STUB) để gateway không nhầm. Tương thích ngược: field cũ còn, nullable.
- Acceptance: unit test không còn metadata giả + mode đúng; suite inference PASS; smoke :8001 PASS; contract minor + openapi + REL/HC-06.
- Evidence (VERIFIED-NOW 2026-10-26, `coordination/claude/evidence/AI-13_2026-10-26/`): test_api RED 2 → GREEN; suite 53 passed / 7 skipped;
  sandbox :8011 200 personalized + metadata null; :8001 restart (PID 16808) 503 product + smoke 6/6; OpenAPI title/thumbnail nullable + recommendation_mode.
  Contract v1.3-rc1 DRAFT + REL trong HANDOFF_OUT.
- Commits: cafd788 (task), 26d1e48 (code + docs) | Checkpoint:
  ```
  Lane: claude
  Changed: inference-service/app/{schemas,services}.py, tests/test_api.py, coordination/claude/api/{AI_API_CONTRACT.md,inference_openapi.json,TWO_TOWER_ARTIFACT.md,examples/recommendation.sandbox_response.json}, HANDOFF_OUT, evidence
  Verified: unit 2 mới PASS; suite 53/7; live sandbox 200 + product 503; smoke :8001 6/6
  Contract touched: yes (v1.3-rc1 DRAFT, recommendation only)
  Next safe task: AI-12a/12c (spec dữ liệu v2) hoặc AI-04 / AI-03a / AI-02a
  ```

### AI-12 — Two-Tower v2 cho sản phẩm (D18 phương án B, roadmap)
- T gốc: T1.7 | Owner: claude | Status: BLOCKED ⇐ bundle thật INT-13 (2026-10-26) — phần độc lập dữ liệu thật xong: 12a/12c (contract `ttv2-data-v1.1` + nhãn `ttv2-labels-v2`),
  12b/12d (feature inductive, train loop, harness, gate D19, verify bundle). Còn: chạy trên bundle thật INT-13 (12d thật, 12e, 12f) — chưa đạt acceptance, không DONE
- Depends on: dữ liệu tương tác hợp lệ của sản phẩm (Codex ghi `user_interactions`, đề xuất INT-13) | Blocks: recommendation `personalized` trên sản phẩm
- Giữ nguyên: Two-Tower v1 (`two_tower-ml100k-v1`, SHA `f28c3794…`) làm baseline nghiên cứu trong sandbox; không xóa model/checkpoint/dữ liệu.
- Bước (mỗi bước có test/bằng chứng riêng; chỉ AI-12f mới chạm sản phẩm):
  - **12a Chuẩn hóa dữ liệu:** spec đầu vào từ Postgres (users, user_preferences→10 danh mục, videos+category, user_interactions) qua export read-only của Codex;
    ID sản phẩm (`usr_*`/`vid_*`) giữ nguyên làm khóa, không hash/modulo; loại video chưa `published`.
  - **12b Mapping/vocabulary:** encoder **inductive**: user = sở thích danh mục (10) + tổng hợp embedding video đã tương tác; video = danh mục (10) + ViT 256-d
    + popularity; vocabulary danh mục versioned; user/video mới có vector từ feature (hết cold-start do one-hot).
  - **12c Tương tác hợp lệ:** positive = favorite/like/share, watch_time ≥ ngưỡng (vd ≥ 50% hoặc ≥ 30 s), click có xem; skip = negative tường minh; lọc bot/trùng;
    spec ngưỡng ghi trong `dataset_spec.md` trước khi thu dữ liệu.
  - **12d Dataset + negative sampling + offline eval:** split theo thời gian (leave-last-k/user), negatives = in-batch + sampled theo popularity (logQ đúng),
    baseline bắt buộc: popularity (chính là mode MVP); metric Recall@10, NDCG@10, coverage, CI95 bootstrap.
  - **12e Train/test/export:** train T4/RTX 3060 (VRAM ≤ 8 GB), unit test toán học, export vector vào **sandbox trước**, manifest version + SHA.
  - **12f Phát hành:** contract minor (personalized cho product), smoke :8001, handoff Codex; nạp collection sản phẩm chỉ khi quality gate đạt + user duyệt.
- **Quality gate (user duyệt D19, 3 giai đoạn):**
  - `TRAIN_EXPERIMENTAL`: train thử với dữ liệu hợp lệ hiện có; artifact chỉ sandbox.
  - `EVAL_READY`: ≥ 200 user, ≥ 5 000 tương tác hợp lệ, ≥ 5 positive/user trong tập eval. Chưa đạt → vẫn thử nghiệm, không tuyên bố kết quả đủ tin cậy.
  - `PRODUCTION_READY`: Recall@10 và NDCG@10 > Popularity trên cùng tập; CI95 (bootstrap) của chênh lệch có cận dưới > 0; coverage ≥ 20%;
    p95 CPU inference ≤ 50 ms/user trên cấu hình benchmark ghi rõ. Lên production chỉ khi user duyệt.
  - Bắt buộc: split theo thời gian, chống leakage/trùng/tương tác không hợp lệ; báo cáo kích thước mẫu, tập candidate, phương pháp CI, benchmark, cold-start.
    Không pseudo-label từ model ngoài. Ngưỡng xem lại nếu quy mô/phân phối thực tế không phù hợp (ghi lý do, user duyệt).
- Evidence 12a/12c (VERIFIED-NOW 2026-10-26, `coordination/claude/evidence/AI-12_2026-10-26/`): data contract `coordination/claude/api/TWO_TOWER_V2_DATA_CONTRACT.md`
  (`ttv2-data-v1`); `ai_core/training/datasets/product_interactions.py` — test RED (module thiếu) → 8/8 PASS (checksum, lý do loại [đính chính: 10 lý do + duplicate, không phải 9], dedup 30 s, nhãn,
  split thời gian không leakage + cold-start, vocabulary versioned, gate D19); ai-core 297 passed; `dataset_spec.md` §3.6 cập nhật; HC-07 cho Codex.
- Evidence 12b/12d + labels v2 + verify (VERIFIED-NOW 2026-10-26, `evidence/AI-12_2026-10-26/README_12bd.md`, SYNTHETIC = chỉ kiểm logic):
  nhãn v2 RED→GREEN, lưới 7 980 cặp 0 xung đột; `two_tower_v2.py` 8 test (feature chỉ từ train, oracle, loại item đã xem, popularity train-only, bootstrap,
  gate từng điều kiện, synthetic không qua production, train > untrained +0.2); `verify_ttv2_bundle.py` + schema/provenance 5 test; ai-core 311 passed.
- Verify bundle thật đầu tiên (VERIFIED-NOW 2026-10-27): Codex INT-15 `20261026T113856Z` — schema/provenance/SHA ACCEPTED, 0 tương tác → gate `NO_DATA`
  (thêm giai đoạn NO_DATA, test RED→GREEN, ai-core 311 passed). Evidence `verify_INT-15_20261026T113856Z.json`. AI-12 vẫn BLOCKED ⇐ dữ liệu tương tác thật.
- Commits: 7dc80ac (D19–D21, task), b261600 (12a/12c), e65bb74 (labels v2, HC-08), 920bf9d (12b/12d), 5a8d837 (v1.1 verify) | Kế: 12b (encoder inductive) + 12d (eval harness, baseline Popularity) trên bundle thật khi INT-13 có dữ liệu;
  có thể chuẩn bị harness với dữ liệu tổng hợp (không dùng làm kết quả).

### AI-09 — Two-Tower recommendation phía AI (D14)
- T gốc: T1.7 | Owner: claude | Status: DONE (2026-10-26) — phạm vi sandbox/artifact/interface; personalized product chuyển AI-12 (D18)
- Depends on: HC-04 (Codex: mapping ID sản phẩm user_id/video_id, collection Milvus, pipeline đồng bộ, nối backend) | Blocks: INT-03 phần personalized thật
- Việc (Claude): đặc tả embedding (dim, chuẩn hóa, metric), schema export + version model, script export có kiểm thử dữ liệu AI; chỉ thử với dataset train
  trong collection/môi trường **sandbox** tách biệt (Codex cấp theo HC-04). KHÔNG chạy `export_two_tower_milvus.py` vào collection sản phẩm khi mapping ID chưa xác minh.
- Acceptance: schema/dim/metric/ID mapping/tiêu chí nghiệm thu được hai làn xác minh trong handoff; test export; nạp thật chỉ sau đó. Tới lúc đó giữ popularity
  fallback, personalized recommendation không DONE.
- Evidence (VERIFIED-NOW 2026-10-26, `coordination/claude/evidence/AI-09_2026-10-26/`; đặc tả `coordination/claude/api/TWO_TOWER_ARTIFACT.md`):
  - Checkpoint `f28c3794…`: user_dim 942 (one-hot user MovieLens), video_dim 1702 (19 genre + pop + one-hot 1682 item), không lưu vocabulary → transductive,
    **không encode được product** (`product_ids_supported=false`).
  - `tests/test_export_two_tower.py` RED 4 → GREEN 4; ai-core suite 289 passed.
  - Export sandbox: 2624 row `ml100k_*`, re-export idempotent (2624 sống, 0 ngoài namespace), ANN recall@10 = 1.0 vs brute-force (53 user);
    service :8011 tạm trỏ sandbox: `ml100k_u_1` 200 (5 gợi ý), user lạ 503, dependency ok. :8001 product không đổi.
  - Export chặn cứng collection sản phẩm; chỉ xóa namespace `ml100k_*`. RE:HC-04 trong HANDOFF_OUT.
- User chọn (D18): A cho MVP + roadmap B → AI-12 (v2), AI-13 (bỏ metadata giả). AI-09 đóng phần sandbox/artifact; v1 giữ làm baseline sandbox.
- Commits: 54fed30 (nhận task), 34ef443 (code + docs) | Checkpoint:
  ```
  Lane: claude
  Changed: ai-core/ai_core/scripts/export_two_tower_milvus.py, ai-core/ai_core/tests/test_export_two_tower.py, coordination/claude/api/{TWO_TOWER_ARTIFACT.md,two_tower_artifact_manifest.json,AI_API_CONTRACT.md}, coordination/claude/{HANDOFF_OUT.md,evidence/AI-09_2026-10-26/**}
  Verified: export tests 4/4; ai-core 289 passed; sandbox 2624 row idempotent, ANN recall 1.0; service sandbox 200/503
  Contract touched: yes (chỉ ghi chú §2.5, schema không đổi)
  Next safe task: chờ user quyết A/B/C; song song AI-04 / AI-03a / AI-02a
  ```

### AI-07 — Vận hành runtime :8001 thật cho Codex
- T gốc: T1.8 | Owner: claude | Status: DONE (2026-10-26)
- Lý do: quyết định user 2026-10-26 — Codex không sao chép/quản lý checkpoint; tích hợp AI chỉ qua HTTP :8001.
  → Claude sở hữu tiến trình inference-service chạy checkpoint thật.
- Depends on: AI-06 (DONE), AI-10; Milvus từ stack Codex lắng nghe `localhost:19530` (UP theo RE:HC-03). | Blocks: INT-01 (phần E2E thật), INT-03, công bố API_READY (D16).
- Acceptance: lệnh chạy chuẩn (uvicorn từ worktree Claude, `CHECKPOINT_DIR` canonical, `MILVUS_HOST` của stack Codex, port 8001,
  `AI_SERVICE_KEY` dùng chung với gateway) ghi trong contract mục Runtime; `GET :8001/health` → `stub_mode=false`, 6 model;
  trạng thái runtime (UP/DOWN + thời điểm) ghi `SESSION.md`. Khi :8001 DOWN, Codex dùng mock — không chặn nhau.
- D16: kiểm model loading, endpoint, health, readiness, request/response, error handling; ghi kết quả từng model, không READY model chưa chạy.
- Thêm phạm vi (user duyệt 2026-10-26 sau AI-06): sửa trong code lỗi Windows stdout cp1252 (`services._warn` print tiếng Việt →
  `UnicodeEncodeError` → 500 plain-text thay vì 503 envelope); có test tái hiện. Tới lúc đó chạy service với `PYTHONUTF8=1`.
- Evidence (VERIFIED-NOW 2026-10-26, `coordination/claude/evidence/AI-07_2026-10-26/README.md`):
  - UTF-8: `tests/test_stdout_encoding.py` RED (`UnicodeEncodeError … 'ỗ'`) → `app/__init__.py` → GREEN; suite 47 passed / 7 skipped không có PYTHONUTF8.
  - Runtime :8001 qua `run_local_8001.cmd` + Start-Process (PID 26396), startup production, Milvus thật; contract §1c ghi lệnh/log/trạng thái.
  - Smoke :8001 media thật 6/6 (examples sinh lại từ :8001) + synthetic 6/6; `/health` stub_mode=false, 6 model, degraded=[],
    dependencies {recommendation_index: missing_collection, visual_index: ok}; log 0 UnicodeEncodeError.
  - Docker → `host.docker.internal:8001/health` 200 (từ `video-ai-gateway-1`, chỉ đọc).
  - Từng model: vit/asr_ctc/highlight_fusion/minigpt/siamese chạy; two_tower nạp nhưng recommendation 503 (collection chưa có, D14) → không READY.
  - Giới hạn: VRAM ≤4 GB chưa đo (CPU-only, AI-04); ingest `/srv/work` path ⇐ HC-05 (Codex chọn phương án).
- Commits: cdb022f (nhận task), a970368 (UTF-8 fix + runtime + evidence + HC-05) | Checkpoint:
  ```
  Lane: claude
  Changed: inference-service/app/__init__.py, inference-service/run_local_8001.cmd, inference-service/tests/test_stdout_encoding.py, coordination/claude/{api/**,evidence/AI-07_2026-10-26/**,HANDOFF_OUT.md,TASKS.md,SESSION.md}
  Verified: encoding test RED→GREEN; suite 47 passed 7 skipped; :8001 smoke real 6/6 + synthetic 6/6; Docker→:8001 health 200
  Contract touched: yes (v1.1-rc1 DRAFT §1b/§1c runtime; schema không đổi)
  Next safe task: release (user duyệt) → công bố API_READY; song song AI-09 phần đặc tả
  ```

### AI-05 — Số liệu evaluation luận án (T5.3 phần AI)
- T gốc: T5.3 | Owner: claude | Status: DONE (user duyệt 2026-11-16; REVIEW đợt 1 2026-11-02)
- Depends on: AI-02, AI-03, AI-04 (hoặc dùng số thật hiện có nếu user chốt dừng thí nghiệm)
- Acceptance: bảng metric 6 model vs baseline, CI, limitation thật, khớp `.claude/evaluation_plan.md`.
- Evidence (VERIFIED-NOW 2026-11-02, `coordination/claude/evidence/AI-05_2026-11-02/SO_LIEU_LUAN_AN.md`): bảng §1 6 model vs baseline, nguồn path:dòng;
  5/6 đạt mục tiêu chính (Mini-GPT người 1.6/5 trượt; highlight tin tức chưa đạt); ★ mới: highlight ×10 từng seed test bóng đá 0.3123 ± 0.0052
  (ensemble tính lại 0.3222 = AI-21); SHA 6 checkpoint = contract; 4 test toán học 13 passed. §7 liệt kê 7 nhóm thiếu, §8 mâu thuẫn nguồn.
  Contract: sửa 2 dòng lỗi thời (tiêu đề §1, ngưỡng 75 → `clip_threshold`), không đổi API.
- Commits: e3fa5f6, (commit này) | Checkpoint: —
- **Đợt 2 (2026-11-12, user: "hãy chuyển sang việc khác" → chọn đo cả 4 nhóm):** thứ tự
  (1) bảng §1–2 theo checkpoint active hiện tại + kết quả âm AI-24…31 (chỉ đọc evidence);
  (2) highlight: mAP, Spearman ρ, IoU đoạn, CI ×10 vs baseline trên test bóng đá 27 hiệp — từ điểm đã lưu, không train, không chọn lại gì;
  (3) ASR RTF (CPU + GPU local, checkpoint active) + Two-Tower coverage/CI bootstrap/latency trên test đã có;
  (4) Siamese Recall@1/5/mAP nếu dựng lại được tập query từ frame còn trên đĩa (không đủ → ghi limitation, không bịa);
  (5) ablation kiến trúc trên Kaggle — thiết kế + cổng đăng ký TRƯỚC khi chạy, mỗi biến thể cùng seed/dữ liệu/ngân sách với bản active.
  Không đổi checkpoint active, không hạ ngưỡng; số mới đánh dấu ★ kèm script + JSON.
- **Ablation A1 (đăng ký 2026-11-12 TRƯỚC khi train):** ViT 4 lớp, block Post-LN + LayerNorm + GELU-MLP 4d (Transformer 2017,
  `ModelConfig.block_style="postln"`, ViT bỏ norm cuối) vs bản dự án Pre-Norm RMSNorm + SwiGLU. Biến thể DUY NHẤT; giữ nguyên `vit.yaml`
  (20k bước, lr 3e-4, wd 0.1, batch 128, warmup 3%), dữ liệu `vit-4cls-jpg` (63.784 frame / 123 video), seed 1337/1338/1339, `eval_vit`.
  Đối chứng = 3 seed Pre-Norm đã có (`dist/kaggle/output/vit/vit_eval.json`: Top-1 0.7430 ± 0.0496, macro-F1 0.7801/0.6809/0.7006).
  Báo: Top-1 + macro-F1 mean ± std, Welch t (3 vs 3, công suất thấp — nói rõ), đường val (ổn định/phân kỳ), số tham số. Chỉ để luận án,
  KHÔNG thay ViT active. Hạn chế đã biết: đối chứng train ở lần chạy trước (môi trường Kaggle có thể khác). Kaggle
  `traininghighlight/ai-core-vit-ablation-postln`, code dataset riêng `traininghighlight/ai-core-ablation` (không đổi dataset `ai-core`).
  **Kết quả 2026-11-12:** kernel dừng ở SANITY (đúng quy tắc, không train): overfit 1 batch thật (32 ảnh, lr 1e-3 không warmup, 300 bước)
  Post-LN loss 1.2606 FAIL vs Pre-Norm 0.0001 PASS (log gốc `kernel-vit`); 3 sanity còn lại PASS. Ghi ở `SO_LIEU_LUAN_AN_v2.md` §6 +
  `ablation_A1_postln_kaggle.log`. Không có Top-1 Post-LN; không nới cổng. Bản A1b (Post-LN + warmup trong sanity) chỉ chạy nếu user duyệt.
- **Ablation A1b (user duyệt "đồng ý" 2026-11-12; đăng ký TRƯỚC khi chạy):** giống A1, khác DUY NHẤT sanity overfit 1 batch thật:
  lr warmup tuyến tính 0→1e-3 trong 100 bước đầu rồi giữ 1e-3 (tổng 300 bước, 32 ảnh seed 0, wd 0), ngưỡng loss < 0.05 GIỮ NGUYÊN.
  Train/eval y hệt A1 (`vit.yaml` đã có warmup 3%). Báo cả hai: A1 (không warmup → FAIL) là kết quả chính về độ ổn định; A1b chỉ trả lời
  "Post-LN có warmup đạt Top-1 bao nhiêu". Nếu A1b sanity vẫn FAIL → ghi kết quả, dừng, không đổi thêm. Kernel cùng id (version 2).
  **Kết quả 2026-11-13:** sanity PASS, train đủ 3 seed. Top-1 0.7275 ± 0.0308 vs Pre-Norm 0.7430 ± 0.0496 (Welch t −0.46, p 0.67);
  macro-F1 0.7129 vs 0.7205 (p 0.84) → không phân biệt được độ chính xác (3 vs 3); khác biệt là ổn định tối ưu (A1). Output tải về
  `D:/data_training_ai/vit_ablation_postln/v2/`; `SO_LIEU_LUAN_AN_v2.md` §6b + `ablation_A1b_compare.{py,json}`. ViT active không đổi.
- **Ablation A2 (user duyệt 2026-11-13; đăng ký TRƯỚC khi code/chạy):** MiniGPT nhỏ (evaluation_plan §2.2) — RoPE (dự án) vs positional
  embedding học (bảng vị trí 1024 × d, cộng vào token embedding). Biến thể DUY NHẤT: `ModelConfig.pos_encoding = rope|learned` (mặc định
  `rope`; MiniGPT active load strict + test). Model d256, 4 lớp, 4 head, vocab 8192 (BPE active), dữ liệu `traininghighlight/viwiki-tokens-8192`
  (train.bin / val.bin, không đổi). Train ctx 256, lr 6e-4, wd 0.1, warmup 3%, min_lr 0.1, batch = như `minigpt_pretrain.yaml`; số bước N CỐ ĐỊNH
  chọn từ bench tốc độ ĐẦU kernel (lớn nhất vừa ngân sách 6 run ≤ 10 h), in ra trước khi train, cùng N cho cả 2 biến thể. Seed 1337/1338/1339.
  Số đo (checkpoint cuối, không chọn theo val): perplexity val ở ctx 256 (chính), 512, 1024 (ngoại suy; PE học dùng vị trí > 255 chưa train —
  báo nguyên trạng); mean ± std, Welch t (3 vs 3, công suất thấp), số tham số. Sanity bắt buộc (gradient check, overfit 1 batch thật cho
  CẢ HAI biến thể); FAIL → dừng, ghi kết quả. Chỉ để luận án; không đổi MiniGPT active. Kernel riêng `ai-core-minigpt-ablation-pe`.
  **Kết quả 2026-11-16:** sanity PASS cả hai, N = 12.500 bước. ppl val ctx256 RoPE 40.30 ± 0.11 vs learned 40.90 ± 0.03 (t 9.13, p 0.008);
  ctx512 61.3 vs 120.1, ctx1024 118.8 vs 243.8 (RoPE ≈ ½). `SO_LIEU_LUAN_AN_v2.md` §8 + `ablation_A2_compare.{py,json}`; output
  `D:/data_training_ai/ai05_a2_pe/output/`. MiniGPT active không đổi.
- **Ablation A3 (user duyệt 2026-11-13; đăng ký TRƯỚC khi trích feature/chạy; ĐÍNH CHÍNH cùng ngày trước khi trích/chạy bất cứ gì):**
  bản đầu ghi đảo hai nhánh. Thực tế (model_spec §2, `inference-service/app/worker.py` vision(), kernel-embed-b1/b2): Fusion active dùng
  embedding BACKBONE **Siamese** đóng băng 256-d (`highlight_features_140.pt`). Đúng là: Highlight Fusion — nguồn token ảnh: Siamese backbone
  đóng băng (đối chứng, vector `vision` có sẵn trong `highlight_features_140.pt`) vs **ViT phân loại** backbone đóng băng (biến thể, 256-d,
  checkpoint active `192d90e4`, `extract_vit_embeddings` cùng cách lấy backbone, trích từ CÙNG frame JPG 1 fps
  `D:/data_training_ai/data/processed/frames_jpg_100/<hiệp>/<hiệp>_sNNNNN.jpg`). Cùng 256 chiều → không lệch dung lượng. Kiểm căn chỉnh trước:
  Siamese backbone trên chính các JPG đó phải tái tạo `vision` đối chứng (cosine trung bình ≥ 0.99 trên 3 hiệp), không đạt → dừng.
  Biến thể DUY NHẤT: vector ảnh mỗi giây (audio, nhãn, split, số giây mỗi hiệp giữ nguyên từ `highlight_features_140.pt`). Hai nhánh train
  trong CÙNG kernel, cùng công thức T1.5e (fusion, d256, dropout 0.3, 4000 bước), seed 1337/1338/1339. Số đo: val F1/giây với τ sweep riêng
  từng seed (chọn τ trên val), sau đó test F1 + AP chấm ĐÚNG MỘT LẦN bằng τ đã chọn; mean ± std, Welch t, số tham số. Biến thể "unfreeze
  2 block cuối" KHÔNG chạy (train end-to-end ~740k ảnh/epoch vượt máy + quota) → ghi hạn chế. Không đổi Fusion active.
  **Kết quả 2026-11-16:** căn chỉnh cosine 1.0000 (7 hiệp); sanity PASS cả hai nhánh. val F1 Siamese 0.2201 ± 0.0003 vs ViT 0.2192 ± 0.0009
  (p 0.20); TEST F1 0.2248 vs 0.2514 (+0.027, p 0.080); AP gộp 0.1708 vs 0.1907 (p 0.016); AP/hiệp p 0.20 → không hiệu nào qua Bonferroni
  (α 0.0125): chưa đủ bằng chứng ViT tốt hơn; Fusion active giữ Siamese. Parity tải về 6/6 khớp. `SO_LIEU_LUAN_AN_v2.md` §9 +
  `ablation_A3_{compare,parity}.*`; output `D:/data_training_ai/ai05_a3_fusion/output/`.
- **Đợt 2 xong 2026-11-16 → DONE (user duyệt "duyệt Done" 2026-11-16):** đủ 5 nhóm — (1) §1–2, (2) §7, (3) §3–4, (4) §5, (5) A1/A1b/A2/A3 §6/6b/8/9.
  Commits đợt 2 A2/A3: 0c53596, bb09ae0, 335748b, (commit này).

### AI-08 — Dọn dẹp dữ liệu/artefact làn AI an toàn (yêu cầu user 2026-10-26)
- T gốc: — | Owner: claude | Status: TODO (task lặp lại: chạy sau mỗi đợt train xong, hoặc khi một ổ chạm `BLOCKED_RESOURCE`)
- Bối cảnh 2026-10-26: C: còn 3.5 GB, D: 1.2 GB, E: 2.2 GB. Ứng viên đã thấy (nhỏ): `ai-core/_probe_ckpt/` 3.2 MB, `ai-core/_tmp_tt/` 0.7 MB
  (untracked), pytest tmp ~0.7 MB. Khảo sát `D:/data_training_ai` chưa xong (du timeout) → bước 1.
- Mục tiêu: giải phóng dung lượng **mà không mất dữ liệu cần cho phát triển tiếp, tái lập kết quả hoặc luận án**.
  Dọn dẹp không được làm dự án lùi lại: sau dọn, mọi test/smoke/manifest phải còn PASS như trước.
- Phạm vi: chỉ path làn Claude — `ai-core/**` (file không track), `inference-service/**` cache, `data/**`, `dist/kaggle/**`,
  `D:/data_training_ai/**`, file tạm do Claude tạo (pytest tmp, `__pycache__`, `/tmp/split`). **Cấm** đụng path Codex
  (`backend`, `cms`, `client`, `node_modules`, Docker image/volume/vhdx), lịch sử git, `.git`.

**Phân loại bắt buộc (mỗi mục 1 lớp, có lý do):**
| Lớp | Ví dụ | Xử lý |
|---|---|---|
| `KEEP` — không bao giờ xóa | checkpoint active 6 model (`ai-core/checkpoints/*/best.pt`, SHA trong contract); nhãn/review/rating của người (export JSON, ASR review 7/60, transcript user đã sửa, human ratings T1.6); frozen test/val (frozen30, fixed10, VIVOS/FLEURS test refs); `data/manifests/**`; file được docs/report trích làm bằng chứng metric; nguồn không tải lại được (SoccerNet đã xóa video gốc, NDA) | giữ nguyên |
| `ARCHIVE` — cần giữ nhưng không cần trên ổ làm việc | checkpoint ứng viên bị loại nhưng có số liệu trong report (vd ASR last134, MiniGPT candidate `70ec4790…`), output Kaggle các version cũ, gói dữ liệu đã dùng xong | chỉ xóa khỏi ổ làm việc **sau khi** đã có bản sao ở nơi lưu trữ user chỉ định và đã kiểm SHA bản sao |
| `REGENERABLE` — tạo lại được bằng lệnh đã ghi | `__pycache__`, pytest tmp, `_probe_*`/`_tmp_*` scratch, feature/keyframe trung gian còn nguồn gốc + lệnh trích lại, zip packet Kaggle còn source | xóa sau khi ghi lệnh tái tạo + user duyệt |
| `UNKNOWN` | không rõ nguồn gốc/không biết ai dùng | **không xóa**, hỏi user |

**Quy trình (không bỏ bước):**
1. **Điều kiện trước:** không có job train/Kaggle/eval đang chạy; không server nào phục vụ thư mục ứng viên (vd ASR review :8891 dùng
   `D:/data_training_ai/asr_domain_expansion_v2_20261022` → KEEP khi AI-02b chưa xong); output Kaggle mới nhất đã tải về
   (Kaggle chỉ giữ version mới nhất).
2. **Khảo sát chỉ đọc:** kích thước, ngày sửa, số file, SHA256 (file ≤ vài GB; thư mục lớn: danh sách file + size), và **ai tham chiếu**
   (grep path trong `docs/`, `data/manifests/`, `ai-core/`, `inference-service/`, `coordination/`, `.claude/`). Có tham chiếu → không
   được `REGENERABLE` trừ khi tham chiếu chỉ là lịch sử và user đồng ý.
3. **Manifest dọn dẹp:** `coordination/claude/cleanup/CLEANUP_<YYYY-MM-DD>.md` + `.json` (path, size, sha256/file-list, lớp, lý do,
   tham chiếu, lệnh tái tạo nếu có, dung lượng dự kiến giải phóng). Commit trước khi xóa bất cứ gì.
4. **User duyệt từng nhóm** trong manifest. Không duyệt = không xóa.
5. **Thực hiện theo lớp:** `ARCHIVE` → sao chép sang nơi lưu trữ user chỉ định (ổ ngoài/cloud) → kiểm SHA bản sao → mới xóa bản gốc.
   `REGENERABLE` → xóa từng path đã duyệt (không wildcard rộng, không `rm -rf` ở thư mục gốc dự án/ổ, không `git clean`).
   Lưu ý: chuyển vào Recycle Bin hay thư mục `_trash` **cùng ổ không giải phóng dung lượng** — chỉ dùng làm bước đệm khi user muốn
   có thời gian kiểm tra trước khi xóa hẳn.
6. **Kiểm sau dọn:** ai-core pytest + inference pytest PASS; 6 checkpoint nạp `stub_mode=false`, SHA khớp contract; script kiểm mọi path
   trong `data/manifests/*.json` còn tồn tại (hoặc có trong danh sách `ARCHIVE` kèm nơi lưu); ASR review/label tool còn mở được nếu đang dùng.
   Có FAIL → dừng, khôi phục từ bản lưu trữ/trash, báo user.
7. **Ghi kết quả:** dung lượng trước/sau từng ổ, danh sách đã xóa/đã lưu trữ, bằng chứng bước 6 → manifest + Evidence task này.
   Ảnh hưởng tới Codex (vd đổi đường dẫn checkpoint) → append handoff trước khi đổi.

- Acceptance mỗi đợt: manifest đã duyệt, dung lượng giải phóng đo được, bước 6 PASS, 0 mục `KEEP`/`UNKNOWN` bị đụng.
- Không bao giờ: xóa để "cho chắc"; xóa thứ duy nhất chứng minh một con số trong báo cáo/luận án; xóa nhãn người; xóa mà không có
  manifest + duyệt; rewrite lịch sử git để giảm `.git`.
- Đợt #1 (2026-10-26, user uỷ quyền tự quyết): **DONE** — xóa 6 mục REGENERABLE trên D:, giải phóng 5,530,226,688 byte
  (D: 1.22 → 6.75 GB); ai-core 285 PASS, inference 37 PASS/1 skip, SHA 6 checkpoint không đổi, server :8891 HTTP 200.
  Manifest + kết quả: `coordination/claude/cleanup/CLEANUP_2026-10-26.md`. Task vẫn TODO cho các đợt sau.
- Đợt #2 (2026-10-30, user duyệt 4 nhóm): **DONE** — xóa 4 parquet gốc công khai có checksum (tin tức + FLEURS train/val) + 4 thư mục scratch
  `D:/tmp`; D: 0.84 → 7.1 GB; ai-core 319, inference 81/10, 6 checkpoint SHA khớp, manifest path 0 thiếu. `coordination/claude/cleanup/CLEANUP_2026-10-30.md`.
- Đợt #3 (2026-11-16, sau AI-05 A2/A3, user duyệt nhóm A+B+C; V.League giữ nguyên): **DONE** — xóa a3smoke (bản sao trùng byte + ckpt smoke),
  11 bản trùng SHA trong thư mục upload Kaggle cũ, 4 build context deploy cũ = 2,543,409,173 byte (= manifest; D: tăng ít hơn vì app khác ghi
  vào D: cùng lúc). SHA 6 checkpoint khớp, validate 6/6, ai-core 331, inference 65/6, 285 bản giữ đúng SHA, 0 path manifest mất do đợt này.
  `coordination/claude/cleanup/CLEANUP_2026-11-16.{md,json}` + `execute_2026-11-16.{py,log}`. Commits `e3b8249` (manifest trước) + `2297148`.
- Evidence: VERIFIED-NOW 2026-10-26 (đợt #1, xem manifest) | Commits: `a5f340f` (manifest trước khi xóa) + commit kết quả | Checkpoint: SESSION.md

### AI-06 — Xác minh nguồn checkpoint + thang sẵn sàng 6 model (ƯU TIÊN 1)
- T gốc: T1.8 | Owner: claude | Status: DONE (2026-10-26)
- Depends on: — | Blocks: AI-01, AI-04, AI-07
- Vấn đề: `inference-service/.env` (local, không commit) trỏ `CHECKPOINT_DIR=D:/data_training_ai/checkpoints` — thư mục đó chỉ có
  4/6 (`asr_ctc`, `highlight_fusion`, `siamese`, `two_tower`), **thiếu `vit`, `minigpt`** → uvicorn local fail khởi động.
  `E:/traning_ai/ai-core/checkpoints` có đủ 6 (SHA ở INVENTORY §3).
- Việc: (1) xác minh 2 checkpoint thiếu: tìm mọi bản `vit`/`minigpt` trên D:/E: (+ output Kaggle đã tải), so SHA với bản active
  `192d90e4…` / `cf9cfa71…`, ghi bản nào là gốc; (2) so SHA 4 model trùng tên giữa D: và E:; (3) chốt 1 nguồn canonical cho
  local + runtime :8001, sửa `.env` local, ghi `inference-service/README.md`; (4) lập bảng thang sẵn sàng cho từng model.
- Thang sẵn sàng (ghi riêng từng mức, có bằng chứng; mức sau chỉ khi mức trước đạt):
  `DECLARED` (có trong registry) → `CKPT_PRESENT` (file + SHA ở nguồn canonical) → `LOADED` (`registry.load_all`, không degraded) →
  `ENDPOINT_OK` (HTTP thật qua uvicorn, Bearer, response đúng schema) → `API_READY` (chỉ trong AI-01 khi có ví dụ thật đóng gói).
  "AI_READY" trong quyết định user = `API_READY` này. Model chưa kiểm chứng đủ mức → không `API_READY`.
- Acceptance: bảng 6 model × 4 mức đầu với lệnh + output + SHA trong `coordination/claude/api/AI_API_CONTRACT.md` mục 1b;
  không xóa/ghi đè dữ liệu trên D:; search/recommendation ghi rõ mức đạt được nếu Milvus chưa có.
- Evidence (đã có từ AI-00, VERIFIED-NOW 2026-10-26, gọi `app.services` trực tiếp — chưa qua HTTP): 6/6 CKPT_PRESENT + LOADED từ
  `E:/traning_ai/ai-core/checkpoints`; vision/asr/highlight/completions chạy; search/recommendation 503 (Milvus tắt).
- Evidence (AI-06, VERIFIED-NOW 2026-10-26, chi tiết `coordination/claude/evidence/AI-06_2026-10-26/README.md`):
  - `find D:/ E:/ … *.pt` (142 file) + `sha256sum`: vit active `192d90e4…` chỉ ở E: (`ai-core/checkpoints` ≡ `dist/kaggle/output/vit/vit_s1338`, gốc Kaggle seed 1338);
    minigpt active `cf9cfa71…` ở E: ≡ D: `minigpt_news/output-v2/news_run/minigpt/best.pt` (gốc) + 4 `pretrain.pt` upload; vocab `649ffc66…` khớp.
    4 model trùng tên D: ≡ E: (best + last). `sha256sum -c` 8 file D: sau task → 8/8 OK, không ghi/xóa gì trên D:.
  - Canonical = `E:/traning_ai/ai-core/checkpoints`; `.env` local `CHECKPOINT_DIR` đổi từ D: sang đây (không commit); `inference-service/README.md` ghi lại.
  - Startup production `uvicorn app.main:app` khi Milvus tắt → `Application startup failed` (MilvusException localhost:19530), exit 3.
  - Launcher bỏ Milvus preflight + `http_ladder.py` trên :8011 → 9/9 PASS: health `stub_mode=False`/6 model/`degraded=[]`; 401 thiếu+sai Bearer;
    vision/asr/highlight/completions 200 + schema hợp lệ; search/recommendation 503 `AI_UNAVAILABLE`.
  - `pytest inference-service/tests` → 37 passed, 1 skipped.
  - Lỗi vận hành phát hiện: không `PYTHONUTF8=1` trên Windows → `services._warn` UnicodeEncodeError → search 500 plain-text thay vì 503. Ghi README/contract; chưa sửa code.
  - Kết quả thang (contract §1b): vit/asr_ctc/highlight_fusion/minigpt = `ENDPOINT_OK*` (* launcher bỏ Milvus preflight); siamese/two_tower = `LOADED` (cần Milvus).
    Không model nào `API_READY`. Startup production đầy đủ ⇐ Milvus của Codex (AI-07).
- Commits: 91b0242 (nhận task), 8d1f053 (evidence + README + contract v0.2 + REL) | Checkpoint:
  ```
  Lane: claude
  Changed: inference-service/README.md, coordination/claude/{api/AI_API_CONTRACT.md,HANDOFF_OUT.md,TASKS.md,SESSION.md,evidence/AI-06_2026-10-26/**}; .env local (không commit)
  Verified: SHA 6 model + D: 8/8 unchanged; uvicorn HTTP ladder 9/9 PASS; prod startup fail khi Milvus tắt (đúng thiết kế); inference pytest 37 passed/1 skipped
  Contract touched: yes (AI-API v0.2 DRAFT, chỉ tài liệu §1b, schema không đổi)
  Next safe task: AI-01
  ```

---

## Lịch sử (chuyển nguyên văn từ `.claude/plan/00_master_plan.md` ngày 2026-10-26)

Follow-up T1.4/T1.6 trước tách làn. Log chi tiết hơn: `.claude/TodoWrite.md` (đóng băng).

### Từ master §3, các dòng thụt lề dưới T1.4

  ASR robustness follow-up **TRAIN/EVAL DONE — VIDEO VALIDATION PENDING (xác nhận2026-10-19)**: Kaggle ai-core-asr-robust v2 COMPLETE, TeslaT4/FP16/seed1337/4000steps, best3500 theo validation; output đã tải trênD:/data_training_ai/asr_robust/outputs-v2. Paired test VIVOS760: WER36.0519→32.9727%/CER13.5446→12.4467% (PASS20/45); FLEURS857: WER76.7465→53.6727%/CER50.5133→23.9063%, vẫn lỗi cao. VIVOS+human FLEURS train≈22.0073h/13557mẫu sau4CTC exclusions, không dùngYouTube30/Whisper drafts; head93→133 giữ prefix, encoder/loss không đổi. Full logs4sanity+step1→4000, checkpoint/config/metric arithmetic/hashes verified; trainVRAM allocated1.203/reserved3.039GiB≤8, chưa chứng nhận inference4GiB. Candidate SHA d03ef0a962220618e90e5ff478a2fbab5ff35dd68deb539a4933eb7c15a4f3de, chưa deploy; activeASR/MiniGPT giữ nguyên. Chỉ1seed, human video refs0/30; fullT1.6 human quality chưa đánh giá lại. @docs/T1.4_asr_robust_training.md; @data/manifests/asr_robust_training.json.
  Real-video paired pilot **DONE TECHNICAL / HUMAN REFERENCES PENDING (2026-10-19)**: sample_01/10/28×ASR cũ/candidate→cùngMiniGPT,6ASR+6summary nonempty, oldASR text3/3 khớp frozen; production helpers/20s/CPUFP32/Torch2.13/temp0/max96, không deploy. Packet D:/data_training_ai/minigpt_real_video_20261015/asr_candidate_comparison_3_20261019/review.html có video/side-by-side/form lời chuẩn+exportCSV riêng; model/media/ref/ratings SHA giữ nguyên. 3tests+browser playback/exportCSV Unicode/desktop+mobile/QC+Go/CMS/Client FULL PASS. Candidate còn transcript nhiễu; MiniGPT vẫn lặp/thêm chi tiết ngoài transcript. Humanrefs0/3 và0/30, CER/WER/điểm human mới null; sharedmean1.6/5/fullT1.6 chưa đổi. @docs/T1.4_asr_candidate_video_pilot.md.
  User feedback + direct-draft control (2026-10-19): user xác nhận đúng nội dung3draft; candidate-ASR MiniGPT card1/3sai,card2đúng. Chạy trực tiếp chính3draft→cùngMiniGPT/temp0/max96 vẫn lỗi: sample10lặp an ninh, sample28lệch tiểu sửNewton;3outputs tái lập cached summaries. Giữ rawfeedback+scopedjudgments, không suy thành điểm1–5/rawASRaccuracy/CER-WERđộc lập; không train/deploy hoặc sửa original refs/weights. @docs/T1.6_confirmed_draft_diagnostic.md.
  MiniGPT pipeline diagnostic **DONE (2026-10-19)**:3draft222/250/271BPEtokens<411, lỗi xảy ra single-pass. Real BPE prefix253train+8val/mask-EOS8val/cachefullforward8steps PASS; audit256train/253sum:144source và11target bị cắt. Train75581sum/303581instances nhưng checkpoint selection chỉ titleROUGE; fixedval129–136sumRL0.174967 vsLead0.209702 (8mẫu chẩn đoán, không globalmetric),3longinputs rawtoken coverage PASS nhưng1reduce lặp94.68%trigram; short inputs vẫn sai ngày/số/entity. No test tuning/weight/production/contract change;16Python tests+4subtests, Go/CMS/Client PASS; Docker engine off. Next: grounded human target dataset/complete labels +sum-based selection +separate long-input quality, chưa tự train/deploy; fullT1.6 vẫn FAIL. @docs/T1.6_pipeline_diagnostic.md; @data/manifests/minigpt_pipeline_diagnostic.json.
  Summary data/recipe **PREPARATION DONE — LABEL AUDIT PENDING (2026-10-19)**: strictscreen76k/4k→391/24; pinnedrawprefix197135rows adds593/40, final984train/64val, preserve originalsplits/reservehash95/5/exclude1000frozenIDs fromIDindex only. Editorialbody/sapo +syntheticASR, no generated/video-test labels/source-target truncation. New opt-in sum-aligned-v1 chooses pairedclean/noisy sumRL, title/cap regression;4clean+1noisypasses=248/62steps/eval62, legacyprofile unchanged. Existingcheckpoint baseline64cases cleanRL0.290132 vsLead0.407114, noisy0.175906 vs0.115482, mean0.233019 (developmentonly/noimprovementclaim). 8384itemchecks/4productionparity/31tests+4subtests/Go/CMS/Client PASS. 48blankauditrows gate training; privatebundle/codezip/owninitcopy verified, noKagglejob/deploy/model/APIchange. Next: human label audit +resolve/reversion/provenance, then smallcandidate train; realtranscriptdomaintransfer unproven/fullT1.6 stillFAIL. @docs/T1.6_aligned_summary_preparation.md; @data/manifests/minigpt_aligned_summary.json.
  Label preflight follow-up **V2 DATA DONE / HUMAN AUDIT PENDING (2026-10-19)**: previous ending check admitted terminal ../.../Unicode ellipsis; corrected shared filter/trainer gate rejects50train+3val. V2=956train/64val, all53 excluded, retained IDs keep split/61val retained+3new, original files/hashes preserved. 4CPU sanity items+41tests/4subtests+8160encodedchecks/4productionparity+Go/CMS/Client PASS. Unchanged checkpoint baseline cleanSumRL0.294504 vsLead0.415168/noisy0.173516 vs0.114252; no trained improvement claim. Budget240/60/eval60. Mechanical evidence48 stored separately, no human verdicts filled;48blankannotations still gate candidate training. No job/deploy/model/API/frozen-eval change; fullT1.6 stillFAIL. @docs/T1.6_label_preflight.md; @data/manifests/minigpt_label_preflight.json.

### Từ master cuối file (sau §5.4)

Follow-up 2026-10-19 — **ALIGNED CANDIDATE TRAIN/EVAL DONE; ASR REGRESSION / NOT DEPLOYED**. User confirmed48v2 pairs via chat with exact ID/hash provenance;956train/64val, seed1337,240clean+60ASR,5validation rounds; private Kaggle ai-core-minigpt-aligned-v2 version1 COMPLETE, output downloaded/verified. Predeclared paired-mean selection chose clean180: clean ROUGE-L0.292511→0.517913, synthetic-ASR0.172177→0.114637; noisy repetition/cap hits increased. No quality PASS from mean improvement; fullT1.6 human gate unmet, shared1.6/5 unchanged. T4 allocated1.055/reserved2.520GiB,507.8s baseline+train/validation,4remote sanity+50local tests/4subtests+Go/CMS/Client PASS. Six post-selection video-control outputs still show ASR failure; no new human score. Candidate5cc63c... retained separately, activecf9cfa... unchanged. Report @docs/T1.6_aligned_training.md, curves/metrics/manifests updated. Next: mixed clean+ASR replay and per-condition non-regression guard; reuse unchanged48pair confirmation, no repeated audit. No new experiment launched; Docker engine unavailable/no liveE2E/six-model4GiB proof.

Follow-up 2026-10-19 — **MIXED REPLAY TRAIN/EVAL DONE; SUMMARY GUARD PASS / NOT DEPLOYED**. Same confirmed956/64 and48pair hashes; seed1337, microbatch4clean+4noisy/effective64,300updates/eval60. Private ai-core-minigpt-replay-v1 version1 COMPLETE;4remote sanity+62local Python tests+Go/CMS/Client PASS. Output/rawprediction means/IDs/checkpoint/config/guard/hashes verified. Only mixed300 eligible: clean ROUGE-L0.292511→0.475816, synthetic-ASR0.172177→0.186158, ASR repetition0.174653→0.162928, cap/EOS equal init. Higher-mean240 rejected for ASR repetition. Auxiliary titleRL0.356232→0.343602 regresses, outside summary guard. T4 runtime446.03s, peak allocated1.056/reserved1.805GiB≤8; not inference4GiB proof. Candidate70ec4790... retained separately, activecf9cfa... unchanged; fullT1.6 human gate unmet/shared1.6/5 unchanged. Report @docs/T1.6_mixed_replay.md, metrics/curves/manifest updated. Next: isolated real-ASR paired evaluation then fresh human ratings before promotion; no frozen-test tuning/repeated48pair audit. Docker engine off/no liveHTTP/E2E; no new real-video generation this task.

Follow-up 2026-10-19 — **MIXED CANDIDATE REAL-VIDEO PILOT DONE / ERRORS OBSERVED / NOT DEPLOYED**. User authorized continuation after training. Mixed300 SHA70ec4790... vs activecf9cfa...,3previously inspected clips×3exact inputs (confirmed draft/activeASR/candidateASR)×2models =18fresh nonempty summaries via production helper, CPUFP32/temp0/max96/18.734s. Active cache parity9/9, prior source/service/weights/frozen media/refs/ratings hashes unchanged; no newASR/train/tuning/human score. Still off-topic/repetitive on actualASR; confirmed Newton draft also fails. Summary proxy guard PASS does not establish real-video quality; do not promote, fullT1.6 human gate/shared1.6/5 unchanged. Reviewpacket onD:/data_training_ai/minigpt_news/mixed_replay_video_pilot_3_v1, escaping test+Playwright desktop/mobile3video playback/9pairs/no overflow+visualQC+Go/CMS/Client PASS. @docs/T1.6_mixed_video_pilot.md; @data/manifests/minigpt_mixed_video_pilot.json. Next: separate real-domain human-authored train/validation on new videos outside frozen30/3diagnostics; keep current48News confirmation, no pseudo-labeling of test clips or relaxed guard.

Follow-up 2026-10-19 — **REAL-DOMAIN DATA PREPARATION DONE / HUMAN LABELS0/40 / TRAIN GATE CLOSED**. User requested proposed new data. Downloaded20newCC videos/4new channels outside all10frozen source videos/6test channels, originals499544485bytes retained onD:/data_training_ai/minigpt_domain_v1_20261019. SeededID/channel grouping:15train videos/3channels→30clips;5val videos/1channel→10clips;40×30s=20min.40WAV/MP4 +80own-ASR inputs(active/candidate),0empty/0overbudget/max229prompt tokens, no human/generated-summary targets. Blank authoring page at localhost8890 withJSONexport/autosave, strictID/mediaSHA/attestation/complete-label/budget/disjoint gate; actualblank import rejected/noacceptedexport.20unit tests+Playwright desktop/mobile40cards/4representative playback/UTF8export/autosave/nooverflow+visualQC+Go/CMS/Client PASS. Frozen source/ref/ratings/production weight hashes unchanged; no train/deploy/externalmodel/Kaggleupload; prior48News confirmation retained. Next: humans write these new transcript-summary labels, import/review before bounded training; source-channel split is not verified speaker identity, smallmostly-news domain/near-dups not certified. @docs/T1.6_real_domain_preparation.md; @data/manifests/minigpt_real_domain.json. FullT1.6 human gate/shared1.6/5 unchanged.


- [x] Follow-up 2026-10-19 — **WHISPERWEB CONVERSION DONE, 40/40 DRAFTS; TRAINING NOT STARTED**. User replaced Clideo with WhisperWeb. Public free local browser workflow, whisper-base multilingual/Vietnamese, fixed configuration: 120 TXT/JSON/SRT exports for 40 new 30s clips (30train/10val), kept separately onD:/data_training_ai/minigpt_domain_v1_20261019/whisperweb_drafts_v1. All IDs/output hashes/TXT-JSON agreement,80clip hashes,7prep packet hashes and8frozen/active-weight hashes PASS; collector self-check +Go/CMS/Client checks PASS. 22clips have mechanical review flags (6unknown end,5repeated8word,14outside clip; overlap). External automatic drafts remain unverified, not human labels or summary targets; no gate bypass, train, deploy or weight/test changes. FullT1.6 quality gate/shared1.6/5 unchanged. Next: listen/correct with machine-assisted provenance and author summaries before separate label intake. Report @docs/T1.6_whisperweb_drafts.md; manifests @data/manifests/minigpt_whisperweb_drafts.json and minigpt_whisperweb_verification.json.

- [x] Follow-up 2026-10-20 — WHISPER REVIEW PREPROCESSING DONE. Prepared40editable Whisper transcripts/40blank summaries,22flagged-first, separate browser drafts and assisted-origin export at localhost8890/whisper_review_v1/index.html.21timing proposals across20clips/40derived SRTs; text/raw120exports/original packet/frozen data/weights unchanged.27unit tests, desktop/mobile browser and Go/CMS/Client builds PASS. No API change. Report @docs/T1.6_whisper_review.md; manifest @data/manifests/minigpt_whisper_review.json.
- [ ] Actual listening/corrections and human summaries remain pending: no direct audio-listening tool in this agent session, no invented semantic verification. Await reviewed_whisper_domain_v1.json, then separate intake preserving external-ASR provenance. No training/deploy or T1.6 quality-gate change.


- [x] Follow-up 2026-10-20 — REVIEW JSON RECEIVED AND ERROR AUDIT DONE. Exact73967-byte export SHA860f8068d0bd... saved in whisper_review_v1/received_860f8068d0bd;40IDs/source/media/copy/protected hashes PASS.40transcripts/39edits/37summaries/33feedback/0exported confirmations;31summary copies/25over95BPE/3blank. User error-review pass is received; no invented approval or WER/CER. Separate vocabulary audit: active93 lacksF/J/W/Z,9digits and punctuation; CharVocab silently drops unknown symbols. Candidate133 covers example identifiers but is not promoted. Reviewed page is Whisper-base Transcribe, not a paired project-ASR score or translation test. No code/API/weights/test/train change. Report @docs/T1.6_whisper_review_intake.md; manifest @data/manifests/minigpt_whisper_review_intake.json.
- [ ] Next: fix ASR label unknown-character handling and define English/number/identifier conventions before targeted supervised data and paired ASR evaluation; concise approved summaries are still required for MiniGPT domain training.


- [x] Follow-up 2026-10-20 — T1.4 STRICT LABEL ENCODING/PREFLIGHT DONE. SharedCharVocab rejects unsupported symbols instead of deleting them; alltrain labels validated before audio/model training. SharedReferenceASRDataset/raw-text metrics cover general/robust evaluation without dropping held-out symbols or growing vocabulary. Actual133symbol train13561/13561roundtrip;13557CTCfeasible/4existing exclusions retained;10567legacyVIVOS labels valid.3val/7testOOVlabels preserved; active93mixed training rejected before audio.80Python tests+Go/CMS/Client builds PASS; checkpoints/IDs/head/datasets/frozen tests/review hashes unchanged. Lossless label convention documented in dataset_spec3.3 and @docs/T1.4_asr_label_contract.md; proof @data/manifests/asr_label_preflight.json. No training, promotion, API change or acoustic quality claim.
- [ ] Next safe task: audio-backed supervised domain examples for English/code switching, numeric/legal identifiers, proper names and compounds; approved references and coverage/head checks before a new bounded ASR experiment. Previous40Whisper reviews remain diagnostic/unapproved, not autoaccepted targets.
