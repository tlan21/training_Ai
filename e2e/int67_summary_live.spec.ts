import { test, expect, request as pwRequest, type APIRequestContext, type Page } from '@playwright/test';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

// INT-67 live (opt-in E2E_INT67_LIVE=1), user choice 2026-12-09: own QA videos only. Two videos titled CLAUDE-QA-INT67-<ts>-*
// are uploaded through the CMS API, summarised, confirmed/approved, checked on the public API + Client, then deleted (afterAll).
// No users are created (admin@local signs in to CMS and Client); preservation.py checks the original data before/after.
// localhost, not 127.0.0.1: the CMS build calls http://localhost:8000; from a 127.0.0.1 page the refresh cookie is cross-site and
// current Chromium drops it, so any page.goto lands on the login form.
const cms = process.env.E2E_CMS_URL ?? 'http://localhost:5173';
const client = process.env.E2E_CLIENT_URL ?? 'http://localhost:3000';
const gateway = process.env.E2E_GATEWAY_URL ?? 'http://127.0.0.1:8000';
const EMAIL = process.env.E2E_CMS_EMAIL ?? 'admin@local';
const PASSWORD = process.env.E2E_CMS_PASSWORD ?? 'admin123';
const FOOTBALL = process.env.INT67_FOOTBALL ?? 'D:/tmp/int68/live/CLAUDE-QA-vleague-5phut.mp4';
const NEWS = process.env.INT67_NEWS ?? 'D:/tmp/int50/qa_news_250s.mp4';
const out = path.resolve('coordination/claude/evidence/INT-67_2026-12-04/live');
const PREFIX = `CLAUDE-QA-INT67-${Date.now()}`;

type Moment = { timestamp: number; text?: string; label?: string; suggested_label?: string; confirmed?: boolean; minute?: string; quote?: string };
type Analysis = { summary?: string; summary_status?: string; key_moments?: Moment[]; digest_genre?: string; ai_generated_clips?: unknown[] };

let api: APIRequestContext;
let auth: { Authorization: string };
const own: Record<string, string> = {};
const steps: { step: string; at: string; detail: unknown }[] = [];
const note = (step: string, detail: unknown = null) => {
  steps.push({ step, at: new Date().toISOString(), detail });
  mkdirSync(out, { recursive: true });
  writeFileSync(path.join(out, 'steps.json'), JSON.stringify({ prefix: PREFIX, videos: own, steps }, null, 1));
};

async function get<T>(endpoint: string, headers: Record<string, string> = auth): Promise<T> {
  const r = await api.get(endpoint, { headers });
  expect(r.status(), endpoint).toBe(200);
  return r.json();
}
const cmsAnalysis = (id: string) => get<Analysis>(`/api/cms/videos/${id}/analysis`);
const publicAnalysis = (id: string) => get<Analysis>(`/api/videos/${id}/analysis`);   // public (Client) route; needs any signed-in user
const jobStatus = async (id: string) => ((await get<{ status: string }[]>(`/api/cms/jobs?video_id=${id}`))[0] ?? { status: '' }).status;

async function upload(kind: string, file: string) {
  const title = `${PREFIX}-${kind}`;
  const r = await api.post('/api/cms/videos', { headers: auth, multipart: { title, file: { name: `${title}.mp4`, mimeType: 'video/mp4', buffer: readFileSync(file) } } });
  expect(r.status(), 'upload ' + kind).toBe(201);
  own[kind] = (await r.json()).video.id;
  note(`uploaded ${kind}`, { id: own[kind], title });
}
async function setCategory(id: string, name: string) {
  const fold = (s: string) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase();
  const found = (await get<{ id: string; name: string }[]>('/api/cms/categories')).find((c) => fold(c.name) === fold(name));
  expect(found, `category ${name}`).toBeTruthy();
  expect((await api.put(`/api/cms/videos/${id}/category`, { headers: auth, data: { category_id: found!.id } })).status()).toBe(200);
}
async function openEditor(page: Page, id: string) {
  page.on('dialog', (d) => d.accept());
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(cms + '/dashboard');
  const form = page.getByLabel('Tên đăng nhập hoặc Email'), home = page.getByRole('heading', { name: 'Tổng quan hệ thống' });
  await expect(form.or(home)).toBeVisible();
  if (await form.isVisible()) {
    await form.fill(EMAIL);
    await page.getByLabel('Mật khẩu', { exact: true }).fill(PASSWORD);
    await page.getByLabel('Duy trì đăng nhập trên thiết bị này').check({ force: true });   // refresh cookie survives page.goto
    await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click();
    await expect(home).toBeVisible();
    await page.waitForLoadState('networkidle');   // one settled session before the next navigation (refresh rotation race, see cms_int59_live)
  }
  await page.goto(`${cms}/subtitles?video_id=${id}`);
  await expect(page.getByTestId('summary-editor')).toBeEnabled({ timeout: 30_000 });
}
const waitWrite = (page: Page, id: string, suffix: string) =>
  page.waitForResponse((r) => new URL(r.url()).pathname === `/api/cms/videos/${id}/${suffix}` && r.request().method() !== 'GET');
async function clientShot(page: Page, id: string, file: string) {
  await page.goto(`${client}/login`);
  await page.getByLabel('Email hoặc Số điện thoại').fill(EMAIL);
  await page.getByLabel('Mật khẩu', { exact: true }).fill(PASSWORD);
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click();
  await expect(page).not.toHaveURL(/\/login$/, { timeout: 15_000 });
  await page.goto(`${client}/videos/${id}`);
  await expect(page.locator('.summary-section')).toBeVisible({ timeout: 30_000 });
  await page.screenshot({ path: path.join(out, file), fullPage: true });
}

test.describe.configure({ mode: 'serial' });
test.skip(process.env.E2E_INT67_LIVE !== '1', 'Opt-in: live stack');

test.beforeAll(async () => {
  api = await pwRequest.newContext({ baseURL: gateway, timeout: 300_000 });
  const r = await api.post('/api/auth/login', { data: { email: EMAIL, password: PASSWORD } });
  expect(r.status()).toBe(200);
  auth = { Authorization: `Bearer ${(await r.json()).access_token}` };
});

test.afterAll(async () => {
  test.setTimeout(20 * 60_000);
  const cleanup: unknown[] = [];
  for (const [kind, id] of Object.entries(own)) {
    await expect.poll(async () => ['completed', 'failed'].includes(await jobStatus(id)), { timeout: 900_000, intervals: [3000, 6000] }).toBe(true).catch(() => {});
    let status = 0;
    for (let i = 0; i < 20; i++) { status = (await api.delete(`/api/cms/videos/${id}`, { headers: auth })).status(); if (status !== 409) break; await new Promise((r) => setTimeout(r, 5000)); }
    cleanup.push({ kind, id, delete: status });
  }
  note('cleanup', cleanup);
  await api?.dispose();
});

test('INT-67 live: upload + process football and news QA videos', async () => {
  test.setTimeout(45 * 60_000);
  await upload('bongda', FOOTBALL);
  await upload('tintuc', NEWS);
  for (const [kind, id] of Object.entries(own)) {
    await expect.poll(() => jobStatus(id), { timeout: 20 * 60_000, intervals: [5000, 10_000] }).toMatch(/^(completed|failed)$/);
    const a = await cmsAnalysis(id);
    note(`pipeline draft ${kind}`, { job: await jobStatus(id), digest_genre: a.digest_genre, summary_status: a.summary_status, summary: a.summary, key_moments: a.key_moments, ai_clips: a.ai_generated_clips?.length ?? 0 });
    expect(await jobStatus(id)).toBe('completed');
  }
});

test('INT-67 live: football — AI suggests, editor confirms in CMS, public only after approval', async ({ page }) => {
  test.setTimeout(10 * 60_000);
  const id = own.bongda;
  await setCategory(id, 'Bóng đá');
  const regen = await api.post(`/api/cms/videos/${id}/summary/regenerate`, { headers: auth });
  const draft = await regen.json();
  note('football regenerate', { status: regen.status(), body: draft });
  expect(regen.status()).toBe(200);
  expect(draft.digest_genre).toBe('match');
  const n = (draft.key_moments as Moment[]).length;
  expect(n).toBeGreaterThan(0);
  for (const m of draft.key_moments as Moment[]) { expect(m.confirmed).toBeFalsy(); expect(m.label ?? '').toBe(''); }

  const before = await publicAnalysis(id);
  note('public before approve', { summary: before.summary ?? null, key_moments: before.key_moments ?? null });
  expect(before.summary ?? '').toBe('');
  expect(before.key_moments ?? []).toHaveLength(0);
  const early = await api.post(`/api/cms/videos/${id}/summary/approve`, { headers: auth });
  note('approve while unconfirmed', { status: early.status(), body: await early.json() });
  expect(early.status()).toBe(422);

  await openEditor(page, id);
  const list = page.getByTestId('key-moments');
  await expect(list.locator('select.moment-label')).toHaveCount(n);
  await page.screenshot({ path: path.join(out, 'cms-football-draft-1440.png'), fullPage: true });
  if (n > 1) await list.locator('button[data-remove]').last().click();   // editor drops the last moment
  const kept = n > 1 ? n - 1 : 1;
  const picked: string[] = [];
  for (let i = 0; i < kept; i++) {
    const label = (draft.key_moments[i] as Moment).suggested_label || 'Tình huống nổi bật';
    await list.locator('select.moment-label').nth(i).selectOption(label);
    picked.push(label);
  }
  const saved = waitWrite(page, id, 'summary');
  await page.getByRole('button', { name: 'Lưu bản nháp' }).click();
  expect((await saved).status()).toBe(200);
  await expect(page.getByTestId('summary-editor')).toHaveValue(/pha nổi bật đã xác nhận/, { timeout: 15_000 });
  await page.screenshot({ path: path.join(out, 'cms-football-confirmed-1440.png'), fullPage: true });
  const approved = waitWrite(page, id, 'summary/approve');
  await page.getByRole('button', { name: 'Duyệt nội dung' }).click();
  expect((await approved).status()).toBe(200);

  const cmsAfter = await cmsAnalysis(id);
  const pub = await publicAnalysis(id);
  note('football approved', { picked, cms_summary: cmsAfter.summary, summary_status: cmsAfter.summary_status, public: { summary: pub.summary, key_moments: pub.key_moments } });
  expect(cmsAfter.summary_status).toBe('approved');
  expect(pub.summary).toBe(cmsAfter.summary);
  expect(pub.summary).toContain(`Trong ${kept} pha nổi bật đã xác nhận`);
  expect(pub.key_moments!.map((m) => m.label)).toEqual(picked);
  for (const m of pub.key_moments!) { expect(m).not.toHaveProperty('suggested_label'); expect(m).not.toHaveProperty('confirmed'); }
  await clientShot(page, id, 'client-football-approved-1440.png');
});

test('INT-67 live: news digest — editor drops a line, digest rebuilt, approved', async ({ page }) => {
  test.setTimeout(10 * 60_000);
  const id = own.tintuc;
  await setCategory(id, 'Tin tức');
  const regen = await api.post(`/api/cms/videos/${id}/summary/regenerate`, { headers: auth });
  const draft = await regen.json();
  note('news regenerate', { status: regen.status(), body: draft });
  if (regen.status() === 422) {   // honest outcome: no trusted line (ASR/gate) — nothing is published
    expect(['TRANSCRIPT_INSUFFICIENT', 'SUMMARY_UNAVAILABLE']).toContain(draft.error?.code);
    expect((await publicAnalysis(id)).summary ?? '').toBe('');
    test.info().annotations.push({ type: 'note', description: `news regenerate 422 ${draft.error?.code}` });
    return;
  }
  expect(regen.status()).toBe(200);
  expect(draft.digest_genre).toBe('news');
  expect(draft.summary).toMatch(/^Điểm tin:/);
  expect((await publicAnalysis(id)).summary ?? '').toBe('');

  await openEditor(page, id);
  await expect(page.getByText('Kiểm tra lại số liệu trước khi duyệt')).toBeVisible();
  await page.screenshot({ path: path.join(out, 'cms-news-draft-1440.png'), fullPage: true });
  const n = (draft.key_moments as Moment[]).length;
  if (n > 1) {
    await page.getByTestId('key-moments').locator('button[data-remove]').last().click();
    const saved = waitWrite(page, id, 'summary');
    await page.getByRole('button', { name: 'Lưu bản nháp' }).click();
    expect((await saved).status()).toBe(200);
  }
  const approved = waitWrite(page, id, 'summary/approve');
  await page.getByRole('button', { name: 'Duyệt nội dung' }).click();
  expect((await approved).status()).toBe(200);
  const kept = n > 1 ? n - 1 : n;
  const pub = await publicAnalysis(id);
  note('news approved', { lines_before: n, public: { summary: pub.summary, key_moments: pub.key_moments } });
  expect(pub.key_moments).toHaveLength(kept);
  expect(pub.summary!.split('\n').filter((l) => l.startsWith('•'))).toHaveLength(kept);
  await clientShot(page, id, 'client-news-approved-1440.png');
});
