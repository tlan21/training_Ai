import { test, expect, request as pwRequest, type APIRequestContext, type Page } from '@playwright/test';
import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';

// INT-68 live (opt-in): real stack. Two QA client accounts (username prefix CLAUDE-QA); the uploaded file name also starts
// with CLAUDE-QA so the private video title matches the preservation rule. The shell deletes the accounts + leftovers afterwards.
const client = process.env.E2E_CLIENT_URL ?? 'http://localhost:3000';
const gateway = process.env.E2E_GATEWAY_URL ?? 'http://127.0.0.1:8000';
const video = process.env.INT68_VIDEO ?? 'D:/tmp/int68/live/CLAUDE-QA-vleague-5phut.mp4';
const ts = process.env.INT68_TS ?? String(Date.now());
const users = ['a', 'b'].map((k) => ({ username: `CLAUDE-QA-int68${k}-${ts}`, email: `int68${k}-${ts}@int68-qa.invalid`, password: `Int68-${ts}-qa!` }));
const out = path.resolve(process.env.INT68_OUT ?? 'coordination/claude/evidence/INT-68_2026-12-07/live');
const steps: { step: string; at: string; detail: unknown }[] = [];
const note = (step: string, detail: unknown) => { steps.push({ step, at: new Date().toISOString(), detail }); mkdirSync(out, { recursive: true }); writeFileSync(path.join(out, 'steps.json'), JSON.stringify(steps, null, 2)); };

test.describe.configure({ mode: 'serial' });
test.skip(process.env.E2E_INT68_LIVE !== '1', 'Opt-in: live stack');

const api: APIRequestContext[] = [];
let highlightId = '';

test.beforeAll(async () => {
  for (const u of users) {
    const anon = await pwRequest.newContext({ baseURL: gateway });
    expect((await anon.post('/api/auth/register', { data: u })).status()).toBe(201);
    const token = (await (await anon.post('/api/auth/login', { data: { email: u.email, password: u.password } })).json()).access_token as string;
    api.push(await pwRequest.newContext({ baseURL: gateway, extraHTTPHeaders: { Authorization: `Bearer ${token}` } }));
  }
  note('setup', { users: users.map((u) => u.username) });
});

async function login(page: Page) {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(`${client}/login`);
  await page.getByLabel('Email hoặc Số điện thoại').fill(users[0].email);
  await page.getByLabel('Mật khẩu', { exact: true }).fill(users[0].password);
  const done = page.waitForResponse((r) => new URL(r.url()).pathname === '/api/auth/login');
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click();
  expect((await done).status()).toBe(200);
  await expect(page).toHaveURL(/\/(feed|onboarding)$/);
}

test('INT-68 live: upload in the assistant → private highlight plays', async ({ page }) => {
  test.setTimeout(30 * 60_000);
  await login(page);
  await page.goto(`${client}/assistant`);
  const upload = page.waitForResponse((r) => r.url().startsWith('http://localhost:9000/raw-videos') && r.request().method() === 'POST', { timeout: 10 * 60_000 });
  const started = page.waitForResponse((r) => /\/api\/users\/me\/highlights\/[^/]+\/start$/.test(new URL(r.url()).pathname), { timeout: 10 * 60_000 });
  const t0 = Date.now();
  await page.getByLabel('Chọn video').setInputFiles(video);
  const storage = await upload;
  note('direct upload', { status: storage.status(), cors: storage.headers()['access-control-allow-origin'] ?? null, ms: Date.now() - t0 });
  expect(storage.status()).toBe(204);
  const start = await started;
  expect(start.status()).toBe(202);
  highlightId = (await start.json()).id;
  await expect(page.getByRole('log')).toContainText('Đã nhận video');
  const card = page.locator('.chat-log .highlight-card');
  await expect(card).toHaveAttribute('data-status', /ready|failed/, { timeout: 25 * 60_000 });
  const state = await (await api[0].get(`/api/users/me/highlights/${highlightId}`)).json();
  note('highlight finished', { ...state, playback_url: state.playback_url ? '(signed url)' : null, ms: Date.now() - t0 });
  expect(state.status, `failed with ${state.error_code}`).toBe('ready');
  expect(state.highlight_seconds).toBeGreaterThanOrEqual(Number(process.env.INT68_MIN_SECONDS ?? 1)); // INT-69: 60
  expect(state.highlight_seconds).toBeLessThanOrEqual(180);
  const player = card.locator('video');
  await expect.poll(() => player.evaluate((v) => (v as HTMLVideoElement).readyState), { timeout: 60_000 }).toBeGreaterThanOrEqual(1);
  const duration = await player.evaluate((v) => (v as HTMLVideoElement).duration);
  note('browser playback', { duration_seconds: duration });
  expect(Math.abs(duration - state.highlight_seconds)).toBeLessThan(2);
  mkdirSync(out, { recursive: true });
  await page.screenshot({ path: path.join(out, 'assistant-live-ready-1440.png') });
});

test('INT-68 live: private to the owner — other user 404, not in public lists or search', async () => {
  expect(highlightId).not.toBe('');
  expect((await api[1].get(`/api/users/me/highlights/${highlightId}`)).status()).toBe(404);
  expect((await api[1].delete(`/api/users/me/highlights/${highlightId}`)).status()).toBe(404);
  expect((await (await api[1].get('/api/users/me/highlights')).json()).items).toHaveLength(0);
  const search = (await (await api[1].get('/api/search', { params: { q: 'CLAUDE-QA-vleague' } })).json()).items ?? [];
  const newest = (await (await api[1].get('/api/videos', { params: { sort: 'newest', limit: 50 } })).json()).items as { title: string }[];
  note('privacy', { other_user_get: 404, search_hits: search.length, newest_titles_with_prefix: newest.filter((v) => v.title.startsWith('CLAUDE-QA')).length });
  expect(search).toHaveLength(0);
  expect(newest.filter((v) => v.title.startsWith('CLAUDE-QA'))).toHaveLength(0);
});

test('INT-68 live: owner deletes → gone', async ({ page }) => {
  await login(page);
  await page.goto(`${client}/assistant`);
  const mine = page.getByRole('complementary', { name: 'Highlight của tôi' });
  await expect(mine.locator('.highlight-card')).toHaveCount(1);
  await mine.getByRole('button', { name: 'Xóa highlight' }).click();
  await expect(mine).toContainText('Chưa có highlight nào');
  expect((await api[0].get(`/api/users/me/highlights/${highlightId}`)).status()).toBe(404);
  note('deleted', { highlight: highlightId });
});
