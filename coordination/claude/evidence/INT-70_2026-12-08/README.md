# INT-70 — Nâng Next.js (Client) theo cảnh báo bảo mật · 2026-12-08

User 2026-12-07: "3 tạo task riêng" (sau khi `next build` dưới agent dừng với SecurityFatalError của Next 16.4.3).

## Advisory (npm audit, client production deps)
`next` 16.0.0–16.4.4, 6 moderate: GHSA-mfr8-8qww-v76h, GHSA-vc7v-qv4w-wrv8, GHSA-7qx7-33qx-rqx2, GHSA-f3mh-rxg3-f5g2,
GHSA-pc58-hwjq-p385, GHSA-rhh4-g77r-r9qj. Bản vá nhỏ nhất **16.5.1** (không major; peer React ^18.2 vẫn hợp lệ).

## Thay đổi — commit `64c67dc`
`next` + `eslint-config-next` 16.4.3 → 16.5.1 (`--save-exact`), lockfile cập nhật. Không đổi code ứng dụng.

## Kiểm thử (VERIFIED-NOW)
- `npm audit --omit=dev`: **0** lỗ hổng (trước: 1 moderate = next).
- Client `tsc --noEmit` sạch; `lint` 0 lỗi (1 cảnh báo có sẵn); `next build` **exit 0** (không còn dừng vì bảo mật).
  Cảnh báo mới chỉ thông tin: "React 18 support is deprecated … removed in Next.js 17"; "inferred workspace root" (repo có 2 lockfile, gốc + client).
- Fixture (`next start -p 3100`): assistant + client_design + client_player + feed_layout + feed_player_ui + client_onboarding_layout
  **115 passed / 20 skipped** (bằng trước: 110 + assistant 5).
- Image `video-ai-client:int70-64c67dc` (`Dockerfile.client`): `npm ci` mới trên image node int11 (không kéo base), lint + build + tsc trong Linux,
  in phiên bản 16.5.1. Deploy `up -d --no-deps --no-build client`; env hash trước = sau (`deploy.txt`); container healthy, `next` 16.5.1.
- Live smoke trên bản đã deploy: `/login`, `/assistant`, `/feed` 200; `int66_wrong_password_live` 4/4; `client_assistant` (API giả lập) 5/5 trên :3000.

## Ngoài phạm vi (ghi nhận)
- Dev dependency (bộ ESLint, không vào image chạy): `cross-spawn` 7.0.0–7.1.0 (critical, Windows) và `minimatch` 7.4.0–11.0.7 (high) — **có từ trước**
  (audit lockfile cũ cho cùng kết quả), không do nâng cấp này. Có thể xử lý bằng `npm audit fix` / overrides trong task riêng.
- Rollback: pin `video-ai-client:int68-6863fe4` trong `docker-compose.cms-completion.yml` + `git revert 64c67dc`.
