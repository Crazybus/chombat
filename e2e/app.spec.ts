import { test, expect, type Page } from '@playwright/test';

// Collect console/page errors per test; the app must run clean.
let errors: string[] = [];
const track = (page: Page) => {
  page.on('console', (m) => {
    if (m.type() === 'error') errors.push(m.text());
  });
  page.on('pageerror', (e) => errors.push(e.message));
};

test.beforeEach(async ({ page }) => {
  errors = [];
  track(page);
});

test.afterEach(() => {
  // 404s for civ icons are tolerated only via the fallback path; nothing else.
  expect(errors.filter((e) => !/Failed to load resource/.test(e))).toEqual([]);
});

test('loads the app and runs a battle sim', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('.nav-brand')).toContainText('CHOMBAT');
  await expect(page.locator('.patch-badge')).toContainText('Update');
  await page.locator('#battle').scrollIntoViewIfNeeded();
  await expect(page.locator('#battle')).toContainText(/Winner:/);
});

test('civ selector offers DLC civs and degrades without an icon', async ({ page }) => {
  await page.goto('/');
  const civBtn = page.locator('button[title="Click to change civilization"]').first();
  await civBtn.click();
  const civInput = page.locator('.civ-list input');
  await civInput.fill('danes');
  await civInput.press('Enter');
  await expect(civBtn).toContainText('Danes');
  // No extracted icon for Danes: fallback initial is shown, not a broken img.
  await expect(civBtn.locator('span.generic-icon')).toHaveText('D');
  const broken = await page.evaluate(() =>
    Array.from(document.querySelectorAll('img.civ-icon')).some((i) => i.complete && i.naturalWidth === 0),
  );
  expect(broken).toBe(false);
});

test('share/export degrade gracefully when clipboard is denied', async ({ page }) => {
  await page.goto('/');
  // Headless Chromium denies clipboard-write here; the app must toast, not throw.
  await page.click('button.nav-btn:has-text("Share")');
  await expect(page.locator('.toast, [class*="toast"]').first()).toBeVisible({ timeout: 5000 });
  await page.click('button.nav-btn:has-text("Export")');
  await expect(page.locator('.toast, [class*="toast"]').first()).toBeVisible({ timeout: 5000 });
});

test('scenario search finds and loads a scenario', async ({ page }) => {
  await page.goto('/');
  await page.fill('.scenario-search', 'champ');
  const first = page.locator('.scenario-item').first();
  await expect(first).toBeVisible();
  await first.click();
  await expect(page.locator('h1, h2, .scenario-title').first()).not.toContainText('UNTITLED');
});
