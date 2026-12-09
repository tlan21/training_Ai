# INT-71 — Real videos for real-user interactions (personalised recommendation) · 2026-12-09

User: "Dữ liệu tương tác thật bạn hãy đẩy lên dần các video thật, publish lên để kiểm tra tính năng gợi ý theo người dùng" → choices:
interactions come from real people using the Client (no synthetic rows in the product DB); mixed local video sets; Client shows
personalised feed behind an experimental flag until PRODUCTION_READY. Then: "hãy bật product vì sản phẩm là đề án báo cáo nên không
phân biệt môi trường không cần đánh dấu tài khoản nào là unknown".

## Seed (VERIFIED-NOW)
- `manifest.json`: 40 videos, 0.89 GB — Tin tức 22, Giáo dục 6, Bóng đá 4, Công nghệ 3, Du lịch 3, Giải trí 2. CC BY (YouTube channels,
  licence checked from metadata / `.info.json`) and CC BY-SA 4.0 (Wikimedia, France–Germany 2018) credited in each description; the two
  V.League 5-min cuts are VPF-copyrighted → description says "chỉ dùng thử nghiệm nội bộ". Frozen test set `highlight_news_test_v1` excluded.
- `seed.py` (resumable, batches of 10, waits for an idle queue, stops if C: < 3 GB): 40/40 jobs completed, category + metadata set
  (`batch*.log`, `state.json`). `publish_clips.py`: one published clip per video — 13 AI highlight compilations, 27 first-60 s
  (no usable AI segment) (`clips*.log`). AI summaries NOT approved (INT-67 showed MiniGPT can invent facts; editor's job).
- Known limit: 10 of the 13 AI compilations are 3–15 s long (CMS compilations have no 60 s fill; INT-69 fill is personal-highlight only).
  User "thay" → `replace_short_clips.py` (`replace.log`): the 10 clips < 30 s replaced by first-60 s clips (new clip cut → published →
  only then old one hidden, CMS DELETE = status rejected, row kept so recorded interactions still export: 158 kept / +6 −16 unchanged).
  Published seeded clips now 36 × 60 s + 40–66 s; three 7–10 s published clips predate INT-71 and were left alone.

## Training origin (VERIFIED-NOW)
Root cause found while building the check: the Two-Tower export only takes `training_origin='product'` users/videos (INT-15), and the
gateway ran `PRODUCT_DATA_ORIGIN=unknown` → 0 rows exported although the DB had real interactions.
- Code `ae6c1c8`: `trainingOrigin` also tags `CLAUDE-QA-*` as test (+ test); compose default `PRODUCT_DATA_ORIGIN=product`.
- Deploy gateway `video-ai-gateway:int71-ae6c1c8` (overlay of int69-efb1afb, `Dockerfile.gateway-overlay`): `deploy_before/after.txt`
  differ only in image + `PRODUCT_DATA_ORIGIN` (value hashes; no secret printed); healthy, `ai_available=true`.
- `backfill_origin.py` → `backfill_manifest.json` (ids only): every row still `unknown` gets the same rule — users 3 product (`khoa minh`,
  `admin` — export takes clients only —, `int40-…` with 0 interactions) / 30 test; videos 85 product / 125 test. After: users product 3 /
  test 48, videos product 85 / test 163, unknown 0.

## Check that interactions count (`check_interactions.sh`, outputs local in D:/tmp — real user data)
ttv2-export (Go, real DB, read-only) → `verify_ttv2_bundle` (schema/provenance, D19 gate) → `interaction_report.py` (ai_core labeler).
First run after the fix: 210 events → 158 kept (52 duplicates), 1 product client, labels +6 / −16, gate TRAIN_EXPERIMENTAL.

## Preservation (`preservation_before/after.json`) — PASS
0 problems. Expected changes, classified: `origin_backfilled` users 33 / videos 170 (only `training_origin` moved off unknown — row hash
recomputed with unknown matches the baseline); `real_activity` 24 new interactions by the real user during the seed; gateway container
recreated; new rows/objects/vectors = the 40 seeded videos + their clips. **`ghost_vectors_cleared` 5 699**: Milvus frame vectors of 124
videos deleted via CMS in Oct–Nov (handler calls DeleteFrames first, 503 if it fails) plus the AI-11 probe (README: "0 row Milvus" after
cleanup) still came back from queries until today; after ~15k inserts Milvus dropped them. No live video lost a vector. Milvus now holds
15 935 entities — the preservation query limit is 16 384, raise/paginate before the next big seed.
