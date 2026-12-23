import { test, expect, freshBackendPerFile, assertNo8080, openPage, jobsTable, seedDate, addDays } from './support/fixtures';

freshBackendPerFile();
assertNo8080();

test('F4 book a job', async ({ page }) => {
  await openPage(page);
  const day = addDays(await seedDate(page), 1); // a future day derived from the date on the page
  await page.getByRole('button', { name: 'Sam Okafor (East)' }).click();
  await expect(page.getByText('No jobs scheduled yet.')).toBeVisible();

  const name = page.getByLabel('Customer name');
  const start = page.getByLabel('Start time', { exact: true });
  const end = page.getByLabel('End time', { exact: true });
  await name.fill('E2E Customer');
  await start.fill(`${day}T10:00`);
  await end.fill(`${day}T11:00`);
  await page.getByRole('button', { name: 'Book job' }).click();

  const rows = jobsTable(page).getByRole('row');
  await expect(rows).toHaveCount(2);
  await expect(rows.nth(1)).toContainText('E2E Customer');
  await expect(rows.nth(1)).toContainText('SCHEDULED');
  await expect(rows.nth(1)).toContainText(`${day}T10:00`);
  await expect(rows.nth(1)).toContainText(`${day}T11:00`);
  await expect(name).toHaveValue('');
  await expect(start).toHaveValue('');
  await expect(end).toHaveValue('');
  await expect(page.getByText('No jobs scheduled yet.')).toHaveCount(0);
});

test('F5 booking needs all fields', async ({ page, net }) => {
  await openPage(page);
  await page.getByRole('button', { name: 'Sam Okafor (East)' }).click();
  await expect(page.getByRole('button', { name: 'Book job' })).toBeVisible();
  const before = net.api.length;
  await page.getByRole('button', { name: 'Book job' }).click();
  await expect(page.getByText('Fill in customer name, start time, and end time.')).toBeVisible();
  // Deterministic barrier instead of a fixed sleep: a later, unrelated round trip (switch technician) must
  // complete; any POST caused by the click was sent before it and is in the log by then.
  const jobsResponse = page.waitForResponse((r) => /\/api\/technicians\/\d+\/jobs/.test(r.url()));
  await page.getByRole('button', { name: 'Jordan Reyes (North)' }).click();
  await jobsResponse;
  const posts = net.api.slice(before).filter((r) => r.startsWith('POST '));
  expect(posts, 'POST requests sent after clicking Book job').toEqual([]);
});

test('F6 booking conflict', async ({ page }) => {
  await openPage(page);
  const day = await seedDate(page); // today's date as shown for the Acme Corp job
  await page.getByRole('button', { name: 'Jordan Reyes (North)' }).click();
  const rows = jobsTable(page).getByRole('row');
  await expect(rows).toHaveCount(3);
  const before = await rows.allInnerTexts();

  await page.getByLabel('Customer name').fill('Conflict Customer');
  await page.getByLabel('Start time', { exact: true }).fill(`${day}T10:00`);
  await page.getByLabel('End time', { exact: true }).fill(`${day}T10:30`);
  await page.getByRole('button', { name: 'Book job' }).click();

  const err = page.getByText(/conflicts with an existing job/);
  await expect(err).toBeVisible();
  await expect(err).toContainText('45-minute travel buffer');
  await expect(rows).toHaveCount(3);
  expect(await rows.allInnerTexts()).toEqual(before);
});
