import { test as base, expect, BrowserContext, Page } from '@playwright/test';
import { restartBackend } from './backend';

/** Request log of one test: URLs containing the monitored marker, and every /api/ request (method + url). */
export interface NetLog {
  hits8080: string[];
  api: string[];
}

/** The port that must never be used by a run. */
export const MONITORED = ':8080';

/** Records into `log` every request of every page in `context`; `marker` is the monitored URL part. */
export function attachRecorder(context: BrowserContext, log: NetLog, marker: string): void {
  context.on('request', (req) => {
    const url = req.url();
    if (url.includes(marker)) log.hits8080.push(`${req.method()} ${url}`);
    if (url.includes('/api/')) log.api.push(`${req.method()} ${url}`);
  });
}

export const test = base.extend<{ net: NetLog }>({
  net: [
    async ({ context }, use) => {
      const log: NetLog = { hits8080: [], api: [] };
      attachRecorder(context, log, MONITORED);
      await use(log);
    },
    { auto: true },
  ],
});
export { expect };

/** Fresh backend (fresh seed) before the first test of a spec file; returns the time taken in ms. */
export function freshBackendPerFile(): void {
  test.beforeAll(async () => {
    if (process.env.NO_RESTART === '1') return; // fallback mode: the runner started a fresh backend
    const ms = await restartBackend();
    console.log(`[restart] backend restarted in ${ms} ms`);
  });
}

/** After every test: asserts that this test (its own log, not shared) sent no request to port 8080. */
export function assertNo8080(): void {
  test.afterEach(({ net }, testInfo) => {
    console.log(`[8080] ${testInfo.title}: page requests to ${MONITORED}: ${net.hits8080.length}`);
    expect(net.hits8080, 'requests sent to port 8080').toEqual([]);
  });
}

export const API = 'http://localhost:18080/api';

export async function openPage(page: Page): Promise<void> {
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'ServiceForge' })).toBeVisible();
}

export function jobsTable(page: Page) {
  return page.getByRole('table').filter({ hasText: 'Customer' });
}

export function stockTable(page: Page) {
  return page.getByRole('table').filter({ hasText: 'Available' });
}

export function stockRow(page: Page, part: string) {
  return stockTable(page).getByRole('row').filter({ hasText: part });
}

/** Date part (YYYY-MM-DD) of the Acme Corp job start, read from the page (seed jobs use the start day). */
export async function seedDate(page: Page): Promise<string> {
  const row = jobsTable(page).getByRole('row').filter({ hasText: 'Acme Corp' });
  const text = (await row.innerText()) ?? '';
  const m = text.match(/(\d{4}-\d{2}-\d{2})T/);
  if (!m) throw new Error('could not read the date from the Acme Corp row: ' + text);
  return m[1];
}

/** Adds days to a YYYY-MM-DD string without hardcoding a date. */
export function addDays(date: string, days: number): string {
  const d = new Date(date + 'T12:00:00Z');
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}

export async function isBold(locator: ReturnType<Page['locator']>): Promise<boolean> {
  return locator.evaluate((el) => parseInt(getComputedStyle(el).fontWeight, 10) >= 600);
}
