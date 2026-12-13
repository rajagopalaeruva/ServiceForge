import { test, expect, freshBackendPerFile, assertNo8080, openPage, stockRow } from './support/fixtures';

freshBackendPerFile();
assertNo8080();

const reserveJob1 = (page: import('@playwright/test').Page) =>
  page.getByRole('button', { name: /^Reserve parts for job #1/ });

test('F7 reserve parts happy path', async ({ page }) => {
  await openPage(page);
  await page.getByRole('button', { name: 'Priya Nair (South)' }).click();
  await page.getByRole('row').filter({ hasText: 'Globex' }).getByRole('button', { name: /Reserve parts/ }).click();
  await page.getByLabel('Part (line 1)').selectOption({ label: 'Thermostat (3 available)' });
  await page.getByLabel('Quantity (line 1)').fill('2');
  await page.getByRole('button', { name: 'Review reservation' }).click();
  await expect(page.getByText(/Reserve the following for job/)).toBeVisible();
  await expect(page.getByRole('listitem').filter({ hasText: '2 x Thermostat' })).toBeVisible();
  await page.getByRole('button', { name: 'Confirm reservation' }).click();

  const status = page.getByRole('status').filter({ hasText: 'Reserved for job #3' });
  await expect(status).toBeVisible();
  await expect(status).toContainText(/Reserved for job #3 \(Globex, \d{4}-\d{2}-\d{2}T[\d:]+\): 2 x Thermostat\./);
  await expect(page.getByLabel('Part (line 1)')).toHaveCount(0);
  await expect(stockRow(page, 'Thermostat').getByRole('cell').last()).toHaveText('1');
});

test('F8 reserve needs part and quantity', async ({ page }) => {
  await openPage(page);
  await page.getByRole('button', { name: 'Jordan Reyes (North)' }).click();
  await reserveJob1(page).click();
  await expect(page.getByText(/Reserve parts for job #1/).first()).toBeVisible();
  await expect(page.getByLabel('Part (line 1)')).toBeVisible();
  await expect(page.getByLabel(/^Part \(line/)).toHaveCount(1);
  await expect(page.getByRole('group', { name: /^Reserve parts for job #1/ })).toBeVisible();
  await page.getByRole('button', { name: 'Review reservation' }).click();
  await expect(page.getByRole('alert').filter({ hasText: 'Choose a part and enter a quantity on every line.' })).toBeVisible();
  await expect(page.getByLabel('Part (line 1)')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Review reservation' })).toBeVisible();
});

test('F9 reserve insufficient stock', async ({ page }) => {
  await openPage(page);
  await page.getByRole('button', { name: 'Jordan Reyes (North)' }).click();
  await reserveJob1(page).click();
  await page.getByLabel('Part (line 1)').selectOption({ label: 'Refrigerant valve (0 available)' });
  await page.getByLabel('Quantity (line 1)').fill('1');
  await page.getByRole('button', { name: 'Review reservation' }).click();
  await expect(page.getByRole('listitem').filter({ hasText: '1 x Refrigerant valve' })).toBeVisible();
  await page.getByRole('button', { name: 'Confirm reservation' }).click();

  await expect(page.getByRole('alert').filter({ hasText: 'Insufficient stock' })).toBeVisible();
  // back in the edit step with the line kept
  const part = page.getByLabel('Part (line 1)');
  await expect(part).toBeVisible();
  expect(await part.evaluate((s: HTMLSelectElement) => s.selectedOptions[0].textContent)).toContain('Refrigerant valve');
  await expect(page.getByLabel('Quantity (line 1)')).toHaveValue('1');
  await expect(page.getByRole('button', { name: 'Review reservation' })).toBeVisible();
  await expect(stockRow(page, 'Refrigerant valve').getByRole('cell').last()).toHaveText('0');
});

test('F10 reserve form lines, back and cancel', async ({ page }) => {
  await openPage(page);
  await page.getByRole('button', { name: 'Jordan Reyes (North)' }).click();
  await reserveJob1(page).click();
  const removes = page.getByRole('button', { name: /^Remove line/ });
  await expect(page.getByLabel(/^Part \(line/)).toHaveCount(1);
  await expect(removes).toHaveCount(0);

  await page.getByRole('button', { name: 'Add another part' }).click();
  await expect(page.getByLabel('Part (line 1)')).toBeVisible();
  await expect(page.getByLabel('Part (line 2)')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Remove line 1' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Remove line 2' })).toBeVisible();

  await page.getByRole('button', { name: 'Remove line 2' }).click();
  await expect(page.getByLabel(/^Part \(line/)).toHaveCount(1);
  await expect(removes).toHaveCount(0);

  await page.getByRole('button', { name: 'Add another part' }).click();
  await page.getByRole('button', { name: 'Cancel' }).click();
  await expect(page.getByLabel('Part (line 1)')).toHaveCount(0);

  await reserveJob1(page).click();
  await page.getByLabel('Part (line 1)').selectOption({ label: 'Capacitor 40µF (12 available)' });
  await page.getByLabel('Quantity (line 1)').fill('1');
  await page.getByRole('button', { name: 'Review reservation' }).click();
  await expect(page.getByRole('button', { name: 'Confirm reservation' })).toBeVisible();
  await page.getByRole('button', { name: 'Back' }).click();
  await expect(page.getByRole('button', { name: 'Review reservation' })).toBeVisible();
  const part = page.getByLabel('Part (line 1)');
  expect(await part.evaluate((s: HTMLSelectElement) => s.selectedOptions[0].textContent)).toContain('Capacitor 40µF');
  await expect(page.getByLabel('Quantity (line 1)')).toHaveValue('1');
});
