import { test, expect, freshBackendPerFile, assertNo8080, openPage, jobsTable, stockTable, isBold } from './support/fixtures';

freshBackendPerFile();
assertNo8080();

const SEED_STOCK: [string, string][] = [
  ['Capacitor 40µF', '12'],
  ['Air filter', '25'],
  ['Contactor relay', '6'],
  ['Thermostat', '3'],
  ['Refrigerant valve', '0'],
];

// Owner decision RV-4 A: the expected text is the real em dash U+2014. The Angular base app shows mojibake
// (double-encoded source), so on Angular this is a KNOWN, listed difference: test.fail() keeps the run green
// and shows the difference. With FRONTEND=react it is a plain test and must pass.
test('F1 subtitle shows the real em dash', async ({ page }) => {
  const angular = (process.env.FRONTEND ?? 'react') === 'angular';
  test.fail(angular, 'known difference: the Angular app shows mojibake instead of U+2014 (RV-4 A, poc-e2e.md)');
  await openPage(page);
  await expect(page.getByText('Feature 1 \u2014 Technician Availability Calendar')).toBeVisible({ timeout: 3000 });
});

test('F1 page loads', async ({ page }) => {
  await openPage(page);
  await expect(page.getByRole('button', { name: /\((North|South|East)\)/ })).toHaveCount(3);
  const jordan = page.getByRole('button', { name: 'Jordan Reyes (North)' });
  const priya = page.getByRole('button', { name: 'Priya Nair (South)' });
  const sam = page.getByRole('button', { name: 'Sam Okafor (East)' });
  await expect(jordan).toBeVisible();
  await expect(priya).toBeVisible();
  await expect(sam).toBeVisible();
  await expect.poll(() => isBold(jordan)).toBe(true);
  expect(await isBold(priya)).toBe(false);
  expect(await isBold(sam)).toBe(false);

  await expect(page.getByRole('heading', { name: 'Parts stock' })).toBeVisible();
  const rows = stockTable(page).getByRole('row');
  await expect(rows).toHaveCount(1 + SEED_STOCK.length); // header + 5
  for (const [name, count] of SEED_STOCK) {
    const row = rows.filter({ hasText: name });
    await expect(row).toHaveCount(1);
    await expect(row.getByRole('cell').last()).toHaveText(count);
  }
});

test('F2 first technician jobs', async ({ page }) => {
  await openPage(page);
  await expect(page.getByRole('heading', { name: 'Scheduled jobs' })).toBeVisible();
  const rows = jobsTable(page).getByRole('row');
  await expect(rows).toHaveCount(3); // header + 2
  await expect(rows.nth(1)).toContainText('Acme Corp');
  await expect(rows.nth(2)).toContainText('Northwind Traders');
  for (const i of [1, 2]) {
    await expect(rows.nth(i)).toContainText('SCHEDULED');
    await expect(rows.nth(i).getByRole('button', { name: /Reserve parts/ })).toBeVisible();
  }
  // ordered by start: Acme 09:00 before Northwind 14:00
  const acme = await rows.nth(1).innerText();
  const nw = await rows.nth(2).innerText();
  expect(acme.match(/T(\d\d:\d\d)/)![1] < nw.match(/T(\d\d:\d\d)/)![1]).toBe(true);
});

test('F3 switch technician', async ({ page }) => {
  await openPage(page);
  const priya = page.getByRole('button', { name: 'Priya Nair (South)' });
  const sam = page.getByRole('button', { name: 'Sam Okafor (East)' });
  await priya.click();
  const rows = jobsTable(page).getByRole('row');
  await expect(rows).toHaveCount(2); // header + Globex
  await expect(rows.nth(1)).toContainText('Globex');
  await expect.poll(() => isBold(priya)).toBe(true);

  await sam.click();
  await expect(page.getByText('No jobs scheduled yet.')).toBeVisible();
  await expect(page.getByRole('table').filter({ hasText: 'Customer' })).toHaveCount(0);
});
