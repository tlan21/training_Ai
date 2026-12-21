# SESSION — làn Claude (điểm resume)

Cập nhật + commit sau mỗi bước (`chore(claude-progress): ...`). Phiên mới đọc file này trước TASKS.md.

## Phiên đang chạy
- **2026-12-21 (AI-43):** audio A 74 video 15,2 h + B 38 video 4,7 h → dataset `asr-pseudo-audio-v3`; kernel `asr-pseudo-label-v3` push CLI rồi gắn secret HF_TOKEN + Save & Run All qua UI (~8 h, ~8 s/cửa sổ; video 1: 30 cửa sổ, giữ 1, im lặng 29). Xong: tải output → D:/tmp/ai43/kout, `pl_v3_review.py`, gửi trang nghe user.
- **2026-12-21 (AI-43 IN_PROGRESS):** đăng ký trước v7 (nguồn A thể thao ~30 h + nguồn B im lặng ~5 h, kernel nhãn giả v3 + cửa sổ nhãn rỗng). Tiếp: candidates.py (yt-dlp CC BY), loại kênh đã dùng.
- **2026-12-21 (INT-73 DONE):** TL;DR trích câu cho bóng đá không clip + bỏ dòng ASR chỉ chữ cái lẻ; gateway `int73-5a030dc`. Tiếp: AI-43 LM có tên riêng (user chọn "LM có tên riêng").
- **2026-12-21 (AI-42 DONE + TRIỂN KHAI):** v6 `4d2c35df` + LM α 0,3 chạy thật (AI-API v3.7). Cổng served PASS (realworld 46,24 → 45,21 %, bóng
  đá 60,32 → 59,91 %, WER xấu hơn), parity 57/57. Rollback `_archive/asr_ctc_c74f7ede/`. Không task IN_PROGRESS. Commit sau 9d5a577 chưa push.
- **2026-12-18 (AI-40 DONE cổng PASS; AI-42 IN_PROGRESS):** đăng ký `70033f7`. `AI-42/lm_dev.py` (v6, chấm verbalize) chạy nền → xong chạy
  `served_compare.py` 1 lần (worker.asr local, A = v5+LM đang chạy, B = v6+LM dev) → đạt thì thay model (archive c74f7ede, lm_decoder.json mới,
  restart, parity với `served_B_football_texts.json`, contract v3.7).
- **2026-12-18 (AI-41 DONE + TRIỂN KHAI):** beam + LM chạy thật (AI-API v3.6, gateway `ai41-80c71eb` API 0.18.2, inference `ai-v3.6-80c71eb`,
  `asr_ctc/lm_decoder.json`); quality tính trên `draft_text`. E2E `vid_dnnrndi7w12e` OK. AI-40 v6 kernel vẫn RUNNING — xong chấm `gate_score.py`;
  nếu v6 thay active thì chỉnh lại LM trên dev cho acoustic mới (lm_decoder.json ghi `acoustic_checkpoint_sha256`).
- **2026-12-18 (AI-40 + AI-41 IN_PROGRESS, song song theo user):** đăng ký `5657234`. AI-40: `vi_numbers.verbalize` + recipe v6 (code `16b2a56`,
  102 test pass), packet `D:/data_training_ai/asr_pseudo_distill_v6_20261218`, kernel `asr-pseudo-distill-guarded-v6` v1 RUNNING (~2 h) → tải
  `E:/tmp/ai40/train_v6`, candidate sang `…_v6_20261218/candidate/`, chấm 1 lần `evidence/AI-40_2026-12-18/gate_score.py`. AI-41: `lm_dev.py`
  chạy nền (log `evidence/AI-41_2026-12-18/lm_dev.log`) → xong chạy `lm_score.py` 1 lần.
- **2026-12-18 (AI-39 DONE, cổng PASS):** v5 bước 3000, sha `c74f7ede…`; realworld_v1 56,08 → 50,81 (CI95 −7,43; −3,10), bóng đá v3 +0,33,
  VIVOS −0,60, FLEURS −3,50; chữ rác trên 24 đoạn "Bỏ" 292 → 120 ký tự. User "đồng ý thay model đang chạy" → ĐÃ THAY: active ASR
  `c74f7ede` (AI-API v3.5), parity 57/57, rollback `_archive/asr_ctc_a0e54b66/`.
- **2026-12-18 (AI-39 IN_PROGRESS):** user "vẫn cứ đẩy lên và training" → 99 đoạn AI-38 thành nguồn train `football_corrected`
  (AI nháp + người sửa). Đăng ký `36a18f7`, code + test 74 pass, packet `D:/data_training_ai/asr_pseudo_distill_v5_20261218`, dataset
  `asr-pseudo-distill-v5`, kernel `asr-pseudo-distill-guarded-v5` v1 RUNNING (~2 h) — commit `718f3b8`. Xong → tải `E:/tmp/ai39/train_v5`,
  copy candidate sang D:, `gate_score.py` bản AI-39 (evidence AI-39) chấm 1 lần + báo ký tự sinh trên 24 đoạn AI-38 "Bỏ".
- **2026-12-18 (AI-38 BLOCKED):** export "Thanh Lan" 99 done / 24 drop nhưng `machine_text_shown: true`; user xác nhận "AI điền, người nghe sửa"
  → không dùng làm test, không chấm. Hỏi user: chép lại mù (người chưa thấy chữ AI) hay dừng; và realworld_v1 có làm giống không.
- **2026-12-17 (AI-38 IN_PROGRESS — chờ nhãn người):** đăng ký trước `49e308e`; 31 video CC BY / 31 kênh mới (1 video không còn), 124 đoạn
  (`football_v4_selection.json`, WAV `E:/tmp/ai38/clips`). Trang chép `C:/Users/PC/Downloads/AI-38_chep_bong_da.html` (13,4 MB). Chờ user xuất
  `football_v4_<tên>.json` → intake, đóng băng sha256 → tái thẩm định `9fe01baa`/`1cf37c61` 1 lần. yt-dlp cần `js_runtimes: node` (không thì 403).
- **2026-12-17 (AI-37 DONE, âm):** train v4 xong (bước 3500, `9fe01baa`); cổng chấm 1 lần: video thật PASS (56,1 → 50,9 %), VIVOS/FLEURS PASS,
  bóng đá v3 FAIL (63,4 → 72,7 %, tệ hơn v3). Nguyên nhân: chèn ký tự rác trên đoạn ồn. Active giữ `a0e54b66`. Không task IN_PROGRESS.
- **2026-12-17 (AI-36 DONE, âm):** train v3 xong (bước 3000, `1cf37c61`); cổng chấm 1 lần: video thật PASS (56,1 → 51,7 %), VIVOS/FLEURS
  PASS, bóng đá v3 FAIL (63,4 → 67,4 %, +4,1 > +1,0). Active giữ `a0e54b66`. Không task IN_PROGRESS; chờ user chọn hướng tiếp.
- **2026-12-15 (AI-36 IN_PROGRESS):** dataset `asr-pseudo-audio-v2` (145 video, 29,6 h). PhoWhisper-large thành gated HF → user đồng ý điều khoản,
  token Read `kaggle-asr-pseudo-label` thành Kaggle secret `HF_TOKEN` (giá trị không ghi ở đâu). Secret KHÔNG cấp cho bản `kernels push` CLI
  (400) → chạy bằng UI "Save Version → Save & Run All" (Version 3, 2026-12-15 01:51 UTC, RUNNING > 12 phút). Chạy lại kernel này: luôn qua UI.
  AI-35 DONE (âm, user "đợi AI-36"). AI-08 đợt #5 DONE (B+D, D: trống 15,8 GB).
  Kernel COMPLETE (6,96 h): 5369 cửa sổ → giữ 2372 = **13,12 h** (44 %; loại chủ yếu thầy bất đồng), 94 kênh, 27/145 video 0 đoạn.
  `pl_v2_review.py` → `pl_v2_report.json`, `pl_v2_spot_selection.json` (seed 3636, SHA 30/30 khớp, không lọt kênh test);
  trang `C:/Users/PC/Downloads/AI-36_kiem_nhan_gia.html` (6,2 MB). **Nghe kiểm ĐẠT** (thanhlan: đúng 27, nhẹ 2, nhiều 1, không lời 0 → 1/30 ≤ 6).
  Recipe `asr-pseudo-distill-v3` (finetune_asr_robust: source `teacher_pseudo_everyday`, CER gộp = TB CER từng đoạn trên 38 đoạn
  news+bóng đá, chốt trước train; test 30 pass). `pack_distill_v3.py` → D:/data_training_ai/asr_pseudo_distill_v3_20261215, dataset
  `asr-pseudo-distill-v3` (ready); 2371 dòng đời thường (13,11 h) + 1740 bóng đá. Kernel `asr-pseudo-distill-guarded-v3` v1 push CLI
  (không cần secret) → **đang train**; xong: tải output, chấm cổng 1 lần (realworld_v1 + bóng đá v3 + VIVOS/FLEURS, greedy).
  Output tải ở E:/tmp/ai36/kout_v3 (chỉ jsonl + 1 phần windows; train đọc thẳng output kernel trên Kaggle).
- **2026-12-14 (AI-35 IN_PROGRESS):** user "hãy làm theo bạn đề xuất": A = test `realworld_v1` người chép (thu đoạn CC BY → trang chép → chờ user),
  B = chỉnh lại decoder LM AI-26 cho `a0e54b66` trên dev. Cổng đăng ký trước trong TASKS §AI-35. D: chỉ còn ~0,3 GB → file tạm để ở E:/C:.
- **2026-12-14 (build lại runtime):** Docker Desktop restart (stack tự lên đủ 13 container). Inference `ai-v3.4-07c4e19` (overlay `07c4e19`), healthy,
  6 SHA = contract, parity 57/57, pipeline video thử giống hệt (bản thử thứ 3 `vid_dnk4viqv0tuh` đã xoá qua CMS). CMS giữ `int68-b405c01`
  (thay đổi sau đó chỉ là chú thích api-types, bundle không đổi). Gateway/client `int72-0aed273`.
- **2026-12-14 (INT-72 DONE):** gateway + client `int72-0aed273` (phụ đề máy gom dòng dễ đọc; mốc bóng đá không trích chữ ASR khi quality < 0,7;
  Client ẩn phụ đề quality < 0,7 tới khi biên tập). 2 video thử CLAUDE-QA: `vid_dnk3n732jq6c` (trước sửa), `vid_dnk4ijzwbrqo` (sau sửa), chưa publish.
- **2026-12-14 (AI-34 DONE):** ASR chưng cất thay active: `asr_ctc` `7c497d43` → `a0e54b66` (AI-API v3.4; bóng đá test v3 CER 71,78 → 63,35 %,
  VIVOS/FLEURS tốt hơn; parity 57/57; rollback `_archive/asr_ctc_7c497d43/`). Image inference giữ `ai-v3.3-f6bc07f`. Không task AI nào
  IN_PROGRESS. Chưa push các commit từ 2d5cbb0.
- **2026-12-09 (INT-71 DONE):** 40 video thật + 40 clip publish; gateway `int71-ae6c1c8` PRODUCT_DATA_ORIGIN=product; training_origin backfill (0 unknown). Kiểm tương tác: `bash coordination/claude/evidence/INT-71_2026-12-09/check_interactions.sh`. Milvus 15 935 vector (gần limit 16 384 của preservation). 10 clip highlight AI chỉ 3–15 s — chờ user quyết thay bằng 60 s. Không task IN_PROGRESS.
- **2026-12-09 (INT-67 DONE):** live trên 2 video CLAUDE-QA (user chọn), 3/3 PASS, preservation PASS. Cài lại Playwright chromium-headless-shell (thư mục ms-playwright mất). CMS phải mở bằng `localhost:5173` (127.0.0.1 → cookie refresh bị Chromium chặn). Không task nào IN_PROGRESS. Nhánh mặc định GitHub = master (đổi qua API).
- **2026-12-09 (checkpoint vào git):** user "bổ sung cập nhật thư mục model push lên nhánh và merge vào master" (repo public) → chọn: chỉ
  `best.pt` đang dùng + `minigpt/bpe_vocab.json`, git thường (`git add -f`, file lớn nhất 52,6 MB). SHA256 = contract. `highlight_fusion`
  (SoccerNet NDA) KHÔNG push → nén `D:/backup/checkpoints/highlight_fusion_2026-12-09.zip` (+SHA256SUMS) để user chép sang máy khác.
- **2026-12-08 ~09:30 (INT-70 DONE):** next 16.5.1, client `int70-64c67dc` deploy. Không task nào IN_PROGRESS. Stack đang chạy:
  gateway int69-efb1afb, cms int68-b405c01, client int70-64c67dc. Chưa push các commit sau f44f5ec.
- **2026-12-08 (sau reboot):** C: 12 GB. Stack bật lại (gateway int69-efb1afb). INT-69 DONE (live 63 s, preservation PASS). INT-70 TODO:
  next 16.4.3 → 16.5.1 (6 advisory moderate). 2 highlight thật của "khoa minh" (07/12) giữ nguyên.
- **2026-12-07 ~16:50 (INT-69 IN_PROGRESS):** user "1 không 2 duyệt 3 tạo task riêng" → INT-67 DEFERRED, INT-69 code + deploy gateway
  `int69-efb1afb`, INT-70 TODO. Live INT-69 tạm dừng: C: ~310 MB (pagefile 18,8 GB). Stack đang chạy.
- **2026-12-07 ~16:40 (stack bật, triển khai + live):** user "bật docker và build kiểm tra". Migration 011 lên DB; real-PG/Mongo PASS;
  deploy gateway/cms `int68-b405c01` + client `int68-6863fe4` (fix Content-Type trùng, phát hiện khi live). INT-68 DONE (live 3/3),
  INT-66 DONE (live 4/4). INT-67 BLOCKED chờ user cho phép tạo lại bản nháp video có sẵn + duyệt 1 video. Không task nào IN_PROGRESS.
  Chờ user: (1) highlight ngắn khi model đề xuất ít (video thử 7 s) — có cần đệm/mở rộng theo timeline score; (2) Next.js 16.4.3 báo lỗ hổng
  (build dưới agent dừng đòi `next upgrade --agent=security`, không chạy). C: ~1,9 GB, D: ~3 GB trống.
- **2026-12-07 (INT-68 IN_PROGRESS — code + fixture xong, chờ stack để kiểm live):** Trợ lý AI phía Client (tìm video bằng câu tiếng Việt +
  highlight cá nhân từ video user tải lên). Backend/API 0.18.0 `908d3e0`, Client `3ec3670`. Go vet/test toàn bộ PASS; Client tsc/lint/build
  (artifact đủ; lệnh build thoát 1 do bước kiểm bảo mật Next.js sau build đòi `next upgrade` — KHÔNG chạy, chờ user); fixture assistant 5/5,
  fixture cũ 110 passed/20 skipped. Còn: real-PG test, áp migration 011 lên DB đang có, build + triển khai gateway/client, kiểm CORS MinIO
  cho form POST, E2E live 1 video bóng đá. Bằng chứng `evidence/INT-68_2026-12-07/README.md`. INT-66/67 BLOCKED chờ stack; AI-33 BLOCKED chờ nhãn.
- **2026-12-04 (AI-33 pha 1 trên Kaggle):** Mr.HiSum đủ 1.000 (566 tin tức + 434 bóng đá; bóng đá hết ứng viên → tin tức bù đúng luật).
  Dataset private `traininghighlight/mrhisum-features-1000` (train 900 / val 100). Kernel `traininghighlight/ai-core-fusion-r10-pretrain`
  v1 đẩy 2026-12-04 (user chọn đẩy thẳng, smoke CPU local bị Claude Code dừng vì RAM thấp). Xong → tải NGAY
  `pretrain_summary.json` + `pretrain/highlight_fusion/best.pt` vào `D:/data_training_ai/mrhisum/pretrain_out/`. Pha 2 (`ai-core-fusion-r10`,
  18 run, kernel_sources = pretrain) chờ nhãn người test 10 + val 5. AI-08 đợt #4 DONE (829da29). Lệnh chờ nền bị reap khi RAM thấp → kiểm tay.
- **2026-11-17 ~16:40 (AI-33 IN_PROGRESS, AI-32 BLOCKED chờ nhãn):** user "tìm dataset có sẵn thay vì thủ công" → chọn Mr.HiSum 1.000 video.
  Đăng ký §2.1 "Vòng 10" (26af488) trước khi tải. Task `AI33_prepare` (`D:\tmp\ai33\prepare.cmd`) chạy ~5–6 h: tải 360p → trích production →
  `D:/data_training_ai/mrhisum/feat/<id>.pt` → xóa mp4; resume theo `index.jsonl` (chạy lại task là tiếp). Xong → `D:\tmp\ai33\prepare.done`.
  2026-11-20: lần 1 bị Ctrl+C 17/11 16:45 ở 62 ok (cửa sổ console bị đóng — lần 2 sau AI-32) → task chạy ẩn qua
  `wscript //B D:\tmp\ai33\run_hidden.vbs`, resume từ index. Kaggle: không kernel nào chạy (A3 COMPLETE 16/11 là lần cuối).
  Tiếp: dataset Kaggle `mrhisum-features-1000` + kernel r10 (pha 1 pretrain, pha 2 = r9 × 2 nhánh); chờ nhãn test 10 + val 5 (trang AI-32).
- **2026-11-17 (AI-32 bước 2–3 xong, CHỜ USER GÁN NHÃN):** feature đường production xong (lần 1 bị ngắt Ctrl+C 12:04 ở 25/30, chạy lại
  task `AI32_prepare` 13:50 → train exit 0, test exit 0). Train 30 video, 54 đoạn CLAUDE_PROPOSED trên 15 video; test 10 video BLIND
  (0 đề xuất, 0 điểm). Trang: `D:/data_training_ai/highlight_news_v2/label_news.html` (key `ai32-news-labels-v1`) và
  `.../test/label_news.html` (mù, key `ai32-news-test-labels-v1`). SHA trong `evidence/AI-32_2026-11-16/proposals_summary.json`.
  Tiếp: nhận 2 file export → intake gộp theo `split_r9.json` (val 8 cố định) → kernel r9.
- **2026-11-16 (AI-08 đợt #3 DONE):** user duyệt A+B+C → xóa 2,543,409,173 byte trên D: (= manifest `CLEANUP_2026-11-16`); kiểm sau dọn PASS (SHA 6 ckpt, validate 6/6, ai-core 331, inference 65/6). V.League giữ. Không task nào IN_PROGRESS.
- **2026-11-16 (AI-05 DONE):** user duyệt "duyệt Done, push và merge sau đó làm việc tiếp theo" → AI-05 DONE, push + merge master.
- **2026-11-16 ~11:50 (AI-05 → REVIEW):** kernel A3 COMPLETE (sanity 5/5 PASS, 6 run ~7.8 phút/run). Output tải về
  `D:/data_training_ai/ai05_a3_fusion/output/` (tải gộp bị MemoryError → tải từng ckpt bằng `--file-pattern`). Parity: 6 best.pt load strict,
  test F1 khớp kernel 6/6. val F1 Siamese 0.2201 vs ViT 0.2192; test F1 0.2248 vs 0.2514 (p 0.08), AP 0.171 vs 0.191 (p 0.016) → không qua
  Bonferroni, Fusion active giữ Siamese. `SO_LIEU_LUAN_AN_v2.md` §9. AI-05 đợt 2 đủ 5 nhóm → REVIEW. Không task AI nào IN_PROGRESS.
  Commit A2/A3 chưa push (chờ user).
- **2026-11-16 (AI-05):** A2 xong — output Kaggle `ai-core-minigpt-ablation-pe` tải về `D:/data_training_ai/ai05_a2_pe/output/`, ghi
  `SO_LIEU_LUAN_AN_v2.md` §8 (RoPE ppl256 40.30 vs learned 40.90; ctx 512/1024 RoPE ≈ ½). A3: trích feature bị ngắt ở 190/195 (máy khởi động
  lại 13/11), chạy lại task `A3_extract_b2` 2026-11-16 ~9:00 (resume theo hiệp; còn 46/273 hiệp, ~1 phút/hiệp). Xong → `D:\tmp\ai25\a3_extract.done`
  → ghép feature + viết kernel train Fusion 2 nhánh × 3 seed theo đăng ký A3.
- **2026-11-16 ~10:30 (AI-05 A3):** trích xong 273/273. Dataset private `traininghighlight/a3-vit-halves-140` (273 file; CLI báo 499 cuối
  nhưng đủ file, status ready). Kernel `traininghighlight/ai-core-fusion-ablation-a3` v1 RUNNING (code `bb09ae0`; smoke CPU 30 bước pass —
  smoke có chấm test của model 30 bước để kiểm luồng, không dùng chọn gì, ghi vào evidence). Xong → tải NGAY output
  (`a3_eval.json` + 6 ckpt) vào `D:/data_training_ai/ai05_a3_fusion/output/`, Welch t, ghi `SO_LIEU_LUAN_AN_v2.md` §9, đóng AI-05.
- **2026-11-12:** AI-31 DONE — football replay v3 (28 đoạn chép tay) guard đạt nhưng test v2 FAIL (CER −0,4 điểm, WER +3,5, CI chạm 0); ASR active vẫn `7c497d43`. Không task AI nào IN_PROGRESS.
- **2026-11-11 (nhãn bóng đá đợt 3):** user xuất review_v1 lần 2 → `received_v1_r2/` (export sha256 `5ab3daf2…`, intake approved `54b140d6…`: 51 = 30 test (không đổi chữ, baseline active khớp 73,56/106,04) + 21 train (+7 mới); 68 chờ). Nhãn train người bóng đá hiện có: v1 21 + v2 7 = 28 đoạn (~9 phút). Còn chép: v1 67 + v2 81 = 148. `received_v1/` (nguồn test khóa) KHÔNG ghi đè.
- **2026-11-11:** AI-30 DONE — test ASR bóng đá v2 59 đoạn/9 kênh (user chép 29 đoạn mới); AI-29 phiên 3 FAIL (CER 74,6→81,2%, im quá mức trên tiếng ồn sân) → AI-29 đóng, ASR active vẫn `7c497d43`. Không task AI nào IN_PROGRESS. Server :8892 (review) chạy bằng `D:/tmp/ai25/review_server.cmd`.
- **2026-11-09:** bản vá bảo mật đã triển khai (gateway/client int11-843a56e, cms int11-6288d60, fixture 64/64; infra restart unless-stopped).
  AI-29: phiên 2 xong (bóng đá FAIL do bịa chữ trên đoạn nhạc), phiên 3 "dạy im lặng" Kaggle `traininghighlight/asr-scratch-guarded-v3`
  lần 1 ERROR ở eval đầu (step 2000, ZeroDivisionError: val non-speech có 0 từ tham chiếu; chưa chấm test, không có ckpt; log
  `D:/data_training_ai/asr_scratch_v2_20261109/output_err/`). Sửa `evaluate()` mẫu số max(1,…) + test (263e7a3); dataset asr-scratch-v2
  version mới; kernel version 2 COMPLETE 13:54, test chấm 1 lần: bóng đá 70,4/97,1 < active nhưng CI ΔCER cận trên +7,6 → FAIL, không thay
  (evidence `AI-29_2026-11-06/README.md` §Session 3). Dọn đĩa 2026-11-09: Docker build cache + 48 image cũ, cache C:, nén docker_data.vhdx 49,3→29,2 GB (Optimize-VHD) → C: 0,2→21 GB; stack bật lại đủ 13 container, healthy.
  (cũ) Xong → tải `D:/data_training_ai/asr_scratch_v2_20261109/output/`, `eval_asr_tests.py <active> <best.pt> <out>` chấm 1 lần.
- **2026-11-06:** AI-28 DONE không promote. AI-29 ASR 25,6M từ đầu — phiên thử Kaggle `traininghighlight/asr-scratch-guarded-v1` RUNNING
  từ ~11:30 (commit 4a1aad9, 12k bước, ~9 h). Xong → tải `D:/data_training_ai/asr_scratch_v1_20261106/output/`, đọc `asr_scratch/history.json`,
  áp luật chạy tiếp (2 eval cuối giảm + WER chọn ≤ 0,85). KHÔNG chấm test ở phiên thử.
- **2026-11-06:** AI-27 DONE không promote (bóng đá không cải thiện). AI-28 phụ đề creator: 6 kênh user duyệt, 294 đoạn 65 phút; Kaggle
  `traininghighlight/asr-football-replay-guarded-v2` RUNNING (commit 08419e8, ~30–40 phút). Xong → tải vào `D:/data_training_ai/asr_football_replay_v2_20261106/output/`,
  đọc guard (MLS chỉ CER), rồi `eval_asr_tests.py <active> <best.pt> <out>` chấm bóng đá 30 + VIVOS/FLEURS một lần.
- **2026-11-05 (AI-26/27):** AI-26 từ điển+LM: dev không cải thiện đáng kể → không triển khai (e9af468). AI-27 FOSD+CV19: Kaggle
  `traininghighlight/asr-public-expansion-guarded-v1` (slug theo title) RUNNING, dataset `asr-public-expand-v1` (commit 3416262), ~2 h.
  Xong → tải ngay vào `D:/data_training_ai/asr_public_expand_v1_20261105/output/`; chấm 30 đoạn bóng đá bằng
  `football_intake.py eval <best.pt> received_v1/intake/approved.json <out>` so active `7c497d43` (CER 73,56%); test VIVOS/FLEURS trong báo cáo.
- **2026-11-05:** AI-25 DONE — ASR active `7c497d43…` (AI-API v3.2; bóng đá CER 84,5→73,6%, VIVOS/FLEURS tốt hơn; parity 44/44; rollback `_archive/asr_ctc_8f879867/`).
  Còn: user chép tiếp review_v1 (75) / review_v2 (119) → vòng ASR sau; human ≥3/5 MiniGPT chưa chấm.
- **2026-11-05 (AI-25, user "Train ngay với 14 đoạn"):** Kaggle `traininghighlight/asr-football-replay-guarded-v1` RUNNING (commit be348a0).
  Xong → tải ngay vào `D:/data_training_ai/asr_football_replay_v1_20261105/output/`, chấm 30 đoạn bóng đá bằng
  `football_intake.py eval <best.pt> received_v1/intake/approved.json <out>` (chỉ dòng split val) so active CER 84,47%; đọc test VIVOS/FLEURS trong báo cáo.
- **2026-11-05:** AI-24 DONE — MiniGPT active `8a62e953…` (AI-API v3.1, cổng v2 12/12, parity 3/3, rollback `_archive/minigpt_cf9cfa71/`).
  AI-25: user đang chép lời; export đợt 1 hiện 25/119 xác nhận (`C:/Users/PC/Downloads/asr_football_review_v1.json`, 2026-11-04 16:57). Intake + fine-tune ASR khi ~70 đoạn (có đủ val).
- **2026-11-04 (AI-25 đợt 2):** user: đợt 1 "giống bản tin" → đợt 2 = 19 video trận đấu CC (5,06 h) duyệt + tải `audio2/`; trang lọc
  `http://127.0.0.1:8892/screen_v2/index.html` (2×20 s/video) chờ user báo số video KHÔNG có bình luận → cắt clip + trang chép lời đợt 2 (ưu tiên trước đợt 1).
  Server tĩnh: `D:	mpi25\serve.cmd` (cổng 8892, gốc `D:/data_training_ai/football_asr_sources`).
- **2026-11-04:** AI-24 v1 cổng FAIL (evidence/AI-24_2026-11-04). User: "Chạy v2, sửa cổng" + AI-25 "Chỉ nhóm A, tải thử 5 giờ".
  v2 Kaggle `traininghighlight/ai-core-minigpt-football-v2` RUNNING (commit a76ffa2) → xong TẢI NGAY vào `D:/data_training_ai/minigpt_football_v2/output_v2/`, đọc gate.
  AI-25: 26 audio 4,91 h ở `D:/data_training_ai/football_asr_sources/audio/`, danh sách `evidence/AI-25_2026-11-04/PILOT_REVIEW.md` chờ user duyệt trước khi đưa CMS.
- **2026-11-03 (D29, user "xóa tóm tắt và làm bước tiếp theo training tóm tắt… bóng đá"):** xóa 5 tóm tắt bịa (c0c4261, `evidence/SUMMARY-CLEANUP_2026-11-03/`).
  AI-24 IN_PROGRESS: Kaggle `traininghighlight/ai-core-minigpt-football-v1` v1 RUNNING (dataset `minigpt-football-v1`, code 807079d/8ef8e07).
  Xong → TẢI OUTPUT NGAY (Kaggle chỉ giữ bản mới nhất) vào `D:/data_training_ai/minigpt_football_v1/output_v1/`, đọc `football_run/gate/football_gate.json`.
  Gate PASS → đề xuất user thay checkpoint (image inference mới + parity); FAIL → báo số liệu, không promote. AI-25: tìm nguồn CC (chỉ metadata) chờ user duyệt.
- **2026-11-03 (API 0.10.0 transcript_quality, "tiếp tục task"):** C: đầy → Docker treo, 7 container infra exit 255 → `docker start` lại, healthy. Commit 6601bd0:
  tỉ lệ âm tiết tiếng Việt (VIVOS 4.859) trong phụ đề; <0.7 không tóm tắt AI, CMS/Client nhãn "CHẤT LƯỢNG THẤP". Go vet/test/build, CMS tsc, Client tsc PASS (lint host lệch ESLint 8.57 → chạy trong Docker build).
  User duyệt prune build cache (20,26 GB trong ổ Docker). Gateway/CMS/Client `int10-6601bd0` deployed healthy; CMS fixture 64 PASS; live regenerate 422 (a51464d,
  `evidence/API-0.10.0_2026-11-03/`). Còn: kế hoạch train domain bóng đá; summary AI cũ của video chất lượng thấp vẫn giữ (chờ user).
- **2026-11-03 (user test 2 video bóng đá CC BY-SA):** 6 model nạp đúng (stub=false). Không có đề xuất highlight = đúng recipe (min_video 120 s, τ 51; video 123 s max 40.5). Phụ đề rỗng = âm thanh Pháp/khán giả, ASR chỉ tiếng Việt (ngoài miền CER 50–58%, D23). Lỗi thật: MiniGPT bịa tóm tắt từ transcript gần rỗng → sửa 26bd596 (≥20 từ mới tóm tắt, bỏ đoạn ASR rỗng, CMS giải thích); gateway/CMS `int09-26bd596`, CMS fixture 78 PASS. 2 video cũ vẫn giữ dữ liệu cũ (chờ user: xóa+tải lại hay để Claude dọn).
- **2026-11-03 (API 0.9.0, user "làm mục A"):** feed category_id + view_count, CMS sort/category_assigned_at (migration 007 áp live, dữ liệu không đổi), header search inline. Gateway `int09-85436a3`, CMS/Client `int09-32083e5`, 175 PASS. INT-05/06/14/50 DONE. Còn mở: INT-03 (AI-12/D19), INT-07/08 (GPU), INT-09 docs, AI-05 §7, AI-12, AI-04.
- **2026-11-03 (L items UI):** INT-04 DONE (client `int06-387ec2a`); INT-05 L xong (CMS `int05-0316dc6`, fixture 77 PASS), còn Danh mục 'N phút trước' cần field API. Còn mở chỉ là mục cần đổi API/owner: view_count feed, search inline, lọc clip theo danh mục, mốc gán danh mục.
- **2026-11-03 ("tiếp tục theo bạn đề xuất"):** INT-06 quyết định owner áp dụng (client `int06-73b13e3`); REVIEW 15 task INT đóng
  (`evidence/REVIEW_2026-11-03/README.md`), INT-17 vá follow-redirects (client `int06-e33e956`, 96/96 PASS). Gate: INT-03 chặn (NO_DATA, AI-12/D19),
  INT-07/08 chặn (máy này không có GPU; cần RTX 3060/GPU user chấp nhận), INT-09 chỉ chuẩn bị được phần ổn định. Chờ user chọn hướng.
- **2026-11-03 ("tiếp tục task"):** INT-05 owner decisions áp dụng (CMS `int05-fd0b418`). INT-06/04/14 batch Stitch Client xong một lượt: client `int06-a52a911`,
  gateway `int06-d41fe71` (sửa `/api/videos` 500), regression 96/96 PASS, QA viewer đã xóa, preservation OK (`evidence/INT-06_2026-11-02/README.md`).
  INT-04/06/14 vẫn PARTIAL: 7 quyết định owner + L items. Kế tiếp: đối chiếu REVIEW (16 task) → gate INT-03/07/08/09 → AI-05 §7, AI-12, AI-04.
- **2026-11-02 (user "kéo lại 2 cho phép xóa…"):** `D:/data_training_ai/highlight_news_v1/` khôi phục từ Kaggle `traininghighlight/highlight-news-v1`
  (highlight_news_labeled.pt sha256 49dca3e1…, intake_report.json; xem PROVENANCE.md tại đó — export JSON gốc/features_news/proposals không khôi phục được).
  Xóa danh mục chỉ còn video đã xóa: DONE (gateway int50-83bacd4). INT-43 DONE. Đang: INT-05 đối chiếu Stitch (4 agent soát 8 màn).
- **INT-50 batch (2026-11-02):** real QA 10/10 PASS (`coordination/claude/evidence/INT-50_2026-11-02/README.md`); INT-41/42/44/47/49/38 DONE; INT-50 PARTIAL (Stitch ⇒ INT-05); INT-43 PARTIAL (phân trang, bulk request). CMS chạy `int50-045988a`.
  ⚠ Phát hiện: `D:/data_training_ai/highlight_news_v1/` (nhãn người tin tức vòng 8 + features train, KEEP theo AI-08 đợt #2) KHÔNG còn trên D:/E: — chưa rõ ai xóa; đã báo user; bản sao có thể ở Kaggle `traininghighlight/highlight-news-v1`.
  Câu hỏi sản phẩm chờ user: danh mục chỉ còn video đã xóa mềm vẫn 409 (giữ theo thiết kế Codex).
- **HO-05 nhận (2026-11-02):** Claude làm toàn bộ dự án; backlog `coordination/claude/OPEN_TASKS.md`. INT-50 chờ user duyệt QA thật + kiểm dung lượng ổ (E: 332 MB). Song song: đối chiếu REVIEW.
- **HC-19 đóng (2026-11-02):** inference v3.0 chạy trong compose (Codex INT-57), Claude đã kiểm. D24 xong phía AI. Còn: AI-05 REVIEW (§7), AI-12 ⇐ INT-15, AI-04 ⇐ RTX 3060.
- **Release #7 (2026-11-02):** AI-23 DONE (AI-API v3.0) lên master. Chờ RE:HC-19; AI-05 REVIEW chờ user chọn §7.
- **AI-23 REVIEW (2026-11-02):** AI-API v3.0 (gỡ /v1 lưu trữ + MinIO/Milvus), image `ai-v3.0-48735ff` parity PASS; chờ user duyệt release; HC-19.
- **Release #6 (2026-11-02):** master ← claude/ai-core (AI-15 DONE, AI-22 DONE, AI-05 REVIEW, D27). Mở: HC-17, HC-18; AI-05 chờ user chọn §7.
- **AI-15 REVIEW (2026-11-02):** cutover bước 2 xong trên branch (v2.0 API_READY, v1.5); chờ user duyệt release; bước 3 ⇐ RE:HC-17.
- **AI-05 REVIEW (2026-11-02):** `evidence/AI-05_2026-11-02/SO_LIEU_LUAN_AN.md`; chờ user chọn bổ sung §7.
- **AI-22 DONE phần Claude (2026-11-02):** runtime AI = container Docker. Image `video-ai-inference:ai-v1.4-62b7e05` parity PASS; HC-16 chờ Codex đổi tag compose. Host :8001 không chạy (dự phòng dev).
- Task: **AI-16 REVIEW (2026-10-29)** — highlight vòng 5 ACTIVE trên :8001 (PID 14896); chờ release. Rollback: `_archive/highlight_fusion_round3_becbd378/`.
- **AI-17 REVIEW:** vòng 6 ACTIVE trên :8001 (PID 27064). Rollback `_archive/highlight_fusion_round5_34199b68/`.
- **AI-18 REVIEW:** vòng 7 ACTIVE trên :8001 (rollback `_archive/highlight_fusion_round6_9b59a7b0/`).
- **AI-19 DONE / AI-20 DONE (giữ vòng 7).** :8001 PID 19884 (vòng 7 active).
- **Release #5 (2026-10-30):** làn AI lên master (AI-API v1.4 + v2.0 DRAFT, D24–D26). :8001 PID 19220 = vòng 8 ×10. Còn mở: AI-15 ⇐ RE:HC-13; AI-12 ⇐ INT-15; AI-04 ⇐ RTX 3060; AI-05.
  mở `D:/data_training_ai/highlight_news_v1/label_news.html` → xuất `highlight_news_labels.json` → Claude chạy
  `dist/kaggle/kernel-fusion-r8/intake_news_labels.py` → đăng ký + train vòng 8 (bóng đá + tin tức).
  **Runtime :8001 UP PID 15852** (code AI-15: /v1 + /v2, worker cùng tiến trình); gateway Codex trỏ :8001 thật. Dataset Kaggle `ai-model-worker-v1` uploaded, kernel chưa push.
- Bước kế: đọc RE:HC-13 → release (user duyệt) → /v2 API_READY, /v1 DEPRECATED → gỡ minio/pymilvus. Release cũng là lúc ghi D24 + sơ đồ đích vào
  PROJECT_STATUS / master plan / kien_truc_va_thuat_toan_ai.md (file chung, theo yêu cầu user 2026-10-29).
- File đang sửa: —
- Lệnh verify dở: —
- Trước đó (2026-10-28): D23 ASR/MiniGPT dừng cải thiện cho MVP; HC-12. AI-12 ⇐ INT-15; AI-04 nghiệm thu ⇐ RTX 3060.

## Task kế an toàn
AI-10 (health/degraded, D15) → AI-07 (:8001 thật + UTF-8, D16) → chuẩn bị release, user duyệt push → công bố API_READY. Chờ: AI-09 (⇐ HC-04).
Giữ `D:/tmp/ai06_20261026/`, `D:/tmp/ai01_20261026/` (D17, không dọn).
Khi chờ (Kaggle/người duyệt): AI-03a (soạn 40 summary), AI-02a (đề xuất 53 clip ASR), AI-04 (VRAM sơ bộ T4).
AI-02b/AI-03b chờ user duyệt. Runtime :8001: DOWN (chưa chạy).

## Phiên trước
- 2026-10-26 — AI-01 DONE: AI-API v1.0, 6 endpoint API_READY, recommendation DRAFT (Milvus thiếu collection reco); openapi + 23 examples thật;
  live smoke 6/6 (real + synthetic); sửa warmup search Milvus. Commits 3fd0259, 2d34c24. Runtime :8001 DOWN. File tạm `D:/tmp/ai01_20261026/`.
- 2026-10-26 — AI-06 DONE: canonical `E:/traning_ai/ai-core/checkpoints` (vit chỉ ở E:, gốc Kaggle vit_s1338; minigpt gốc D: news_run);
  thang §1b: 4 model ENDPOINT_OK* (launcher bỏ Milvus preflight), siamese/two_tower LOADED (Milvus tắt); HTTP 9/9 PASS; inference 37 PASS/1 skip;
  contract v0.2 DRAFT. Phát hiện: Windows cần `PYTHONUTF8=1`; startup thật cần Milvus. Commits 91b0242, 8d1f053. File tạm `D:/tmp/ai06_20261026/`.
- 2026-10-26 — AI-08 đợt #1 DONE: xóa 6 mục REGENERABLE trên D: (manifest `coordination/claude/cleanup/CLEANUP_2026-10-26.md`),
  D: 1.22 → 6.75 GB; ai-core 285 PASS, inference 37 PASS/1 skip, SHA checkpoint không đổi. Task kế: AI-06.
- 2026-10-26 — Release #1: master ff 39ff344 → 96ebc24 (user duyệt), Codex worktree ff sạch; ghi D9–D12, HC-03 (Milvus, dung lượng C:/E:).
  Task kế: AI-06 (chưa bắt đầu).
- 2026-10-26 — Ghi quyết định user D1–D8 (PROJECT_STATUS mục 5): tách AI-02a/b/c, AI-03a/b/c; thêm AI-07; AI-04 TODO (sơ bộ T4);
  contract v0.1 (thang sẵn sàng, runtime :8001 thuộc Claude); rút HC-01, mở HC-02 cho Codex. Chỉ tài liệu.
- 2026-10-26 — AI-00 tách làn + kiểm kê.
  ```
  Lane: claude
  Changed: coordination/**, AGENTS.md, .claude/CLAUDE.md, .claude/plan/00_master_plan.md §0/§3/§5.4, my-agent/agent/instructions.md §4.0
  Verified: ai-core pytest 285 passed; inference pytest 37 passed/1 skipped; 6 ckpt nạp thật stub_mode=false; Go vet/test/build, CMS tsc/build, Client tsc/lint/build PASS
  Contract touched: no (AI API Contract v0 DRAFT mới tạo, chưa đổi code)
  Next safe task: AI-06
  ```
