import { test, expect, freshBackendPerFile, assertNo8080, openPage, stockRow, stockTable, API } from './support/fixtures';

freshBackendPerFile();
assertNo8080();

const cell = (page: import('@playwright/test').Page, part: string) => stockRow(page, part).getByRole('cell').last();

test('F11 refresh stock', async ({ page, request, net }) => {
  await openPage(page);
  await expect(cell(page, 'Air filter')).toHaveText('25');

  // change the backend directly, not through the UI
  const res = await request.post(`${API}/jobs/1/reservations`, { data: { lines: [{ partId: 2, quantity: 1 }] } });
  expect(res.url(), 'the request fixture must hit 18080').toBe('http://localhost:18080/api/jobs/1/reservations');
  expect(res.url()).not.toContain(':8080');
  expect(res.status()).toBe(201);

  // 'not reloaded by itself': an unrelated UI round trip (switch technician) is the barrier; then no GET /api/parts
  // may be in the log since the POST, and the cell is unchanged.
  const apiBefore = net.api.length;
  const jobsResponse = page.waitForResponse((r) => /\/api\/technicians\/\d+\/jobs/.test(r.url()));
  await page.getByRole('button', { name: 'Priya Nair (South)' }).click();
  await jobsResponse;
  expect(net.api.slice(apiBefore).filter((r) => r.startsWith('GET ') && r.includes('/api/parts'))).toEqual([]);
  await expect(cell(page, 'Air filter')).toHaveText('25'); // page did not reload by itself

  await page.getByRole('button', { name: 'Refresh stock' }).click();
  await expect(cell(page, 'Air filter')).toHaveText('24');
  await expect(cell(page, 'Capacitor 40µF')).toHaveText('12');
  await expect(cell(page, 'Contactor relay')).toHaveText('6');
  await expect(cell(page, 'Thermostat')).toHaveText('3');
  await expect(cell(page, 'Refrigerant valve')).toHaveText('0');
});

test('F12 stock load failure', async ({ page }) => {
  await page.route('**/api/parts', (route) => route.abort());
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'ServiceForge' })).toBeVisible();
  await expect(page.getByRole('alert').filter({ hasText: 'Could not load the stock.' })).toBeVisible();
  await expect(page.getByText('No parts in stock.')).toHaveCount(0);

  await page.unroute('**/api/parts');
  await page.getByRole('button', { name: 'Refresh stock' }).click();
  await expect(stockTable(page)).toBeVisible();
  await expect(stockTable(page).getByRole('row')).toHaveCount(6);
  await expect(page.getByRole('alert').filter({ hasText: 'Could not load the stock.' })).toHaveCount(0);
});
