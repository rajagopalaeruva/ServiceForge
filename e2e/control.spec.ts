import { test as base, expect } from '@playwright/test';
import { attachRecorder, NetLog } from './support/fixtures';

// Positive control for the "no request to port 8080" check (RV-3 A).
// Port 8080 must never be used by a run, so this control does NOT touch it. It attaches the SAME recorder
// function (attachRecorder, the one the real guard uses) with a different monitored marker, ':18999', and
// sends a request to a closed port 18999. The connection is refused, but the request event still fires, so
// the recorder must log it. If it logs nothing, the 8080 check could not have caught a request either.
// This proves the recorder code path, not the marker ':8080' itself (that string is one constant, MONITORED).
base('control: recorder catches a request to a closed port (18999, not 8080)', async ({ browser }) => {
  const context = await browser.newContext();
  const log: NetLog = { hits8080: [], api: [] };
  attachRecorder(context, log, ':18999');
  const page = await context.newPage();
  await page.goto('http://localhost:18999/x').catch(() => undefined); // refused: expected
  await expect.poll(() => log.hits8080.length, { timeout: 5000 }).toBe(1);
  expect(log.hits8080[0]).toBe('GET http://localhost:18999/x');
  await context.close();
});
