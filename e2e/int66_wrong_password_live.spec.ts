import { test, expect } from '@playwright/test';
import { mkdirSync } from 'node:fs';
import path from 'node:path';

// INT-66 live (opt-in): wrong password on the real CMS and Client shows the friendly Vietnamese text, never server text.
// Uses an address that does not exist, so nothing is written (no account, no session).
const out = path.resolve('coordination/claude/evidence/INT-66_2026-12-04/live');
test.skip(process.env.E2E_INT66_LIVE !== '1', 'Opt-in: live stack');

for (const width of [390, 1440]) {
  test(`INT-66 live ${width}: CMS wrong password`, async ({ page }) => {
    await page.setViewportSize({ width, height: width === 390 ? 844 : 900 });
    await page.goto(process.env.E2E_CMS_URL ?? 'http://localhost:5173/login');
    await page.getByLabel('Tên đăng nhập hoặc Email').fill('nobody@int66-qa.invalid');
    await page.getByLabel('Mật khẩu', { exact: true }).fill('wrong-pass-123');
    const res = page.waitForResponse((r) => new URL(r.url()).pathname === '/api/auth/login');
    await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click();
    const body = await (await res).json();
    expect(body.error.code).toBe('INVALID_CREDENTIALS');
    await expect(page.locator('body')).toContainText('Email hoặc mật khẩu không đúng');
    await expect(page.locator('body')).not.toContainText(/Invalid email|Missing or invalid access token/);
    mkdirSync(out, { recursive: true });
    await page.screenshot({ path: path.join(out, `cms-wrong-password-${width}.png`) });
  });

  test(`INT-66 live ${width}: Client wrong password`, async ({ page }) => {
    await page.setViewportSize({ width, height: width === 390 ? 844 : 900 });
    await page.goto(`${process.env.E2E_CLIENT_URL ?? 'http://localhost:3000'}/login`);
    await page.getByLabel('Email hoặc Số điện thoại').fill('nobody@int66-qa.invalid');
    await page.getByLabel('Mật khẩu', { exact: true }).fill('wrong-pass-123');
    const res = page.waitForResponse((r) => new URL(r.url()).pathname === '/api/auth/login');
    await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click();
    expect((await (await res).json()).error.code).toBe('INVALID_CREDENTIALS');
    await expect(page.locator('body')).toContainText('Email hoặc mật khẩu không đúng');
    await expect(page.locator('body')).not.toContainText(/Invalid email|Missing or invalid access token/);
    mkdirSync(out, { recursive: true });
    await page.screenshot({ path: path.join(out, `client-wrong-password-${width}.png`) });
  });
}
