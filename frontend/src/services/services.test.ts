import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { errorMessageOf, ApiRequestError } from './http';
import { bookJob, getJobsForTechnician, getTechnicians } from './technicianService';
import { getParts, reserveParts } from './partsService';

const BASE = 'http://localhost:8080/api';

function reply(status: number, body: unknown) {
  return vi.fn().mockResolvedValue({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  });
}

describe('services', () => {
  beforeEach(() => vi.unstubAllGlobals());
  afterEach(() => vi.unstubAllGlobals());

  it('GET /technicians', async () => {
    const f = reply(200, [{ id: 1, name: 'A', region: 'N' }]);
    vi.stubGlobal('fetch', f);
    expect(await getTechnicians()).toEqual([{ id: 1, name: 'A', region: 'N' }]);
    expect(f).toHaveBeenCalledWith(`${BASE}/technicians`, { method: 'GET' });
  });

  it('GET /technicians/{id}/jobs', async () => {
    const f = reply(200, []);
    vi.stubGlobal('fetch', f);
    await getJobsForTechnician(7);
    expect(f.mock.calls[0][0]).toBe(`${BASE}/technicians/7/jobs`);
  });

  it('POST /jobs sends the body as JSON with the datetime-local strings unchanged', async () => {
    const f = reply(201, { id: 9 });
    vi.stubGlobal('fetch', f);
    const body = { technicianId: 3, customerName: 'X', startTime: '2026-07-10T10:00', endTime: '2026-07-10T11:00' };
    await bookJob(body);
    expect(f).toHaveBeenCalledWith(`${BASE}/jobs`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
  });

  it('GET /parts and POST /jobs/{id}/reservations', async () => {
    const f = reply(200, []);
    vi.stubGlobal('fetch', f);
    await getParts();
    await reserveParts(3, { lines: [{ partId: 4, quantity: 2 }] });
    expect(f.mock.calls[0][0]).toBe(`${BASE}/parts`);
    expect(f.mock.calls[1][0]).toBe(`${BASE}/jobs/3/reservations`);
    expect(f.mock.calls[1][1].body).toBe('{"lines":[{"partId":4,"quantity":2}]}');
  });

  it('rejects with the ApiError body on a non-2xx answer', async () => {
    vi.stubGlobal('fetch', reply(409, { message: 'Insufficient stock' }));
    const err = await getParts().catch(e => e);
    expect(err).toBeInstanceOf(ApiRequestError);
    expect(err.status).toBe(409);
    expect(errorMessageOf(err, 'fallback')).toBe('Insufficient stock');
  });

  it('uses the fallback for a network failure and for an error without message', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')));
    const net = await getParts().catch(e => e);
    expect(errorMessageOf(net, 'fallback')).toBe('fallback');
    vi.stubGlobal('fetch', reply(500, {}));
    const empty = await getParts().catch(e => e);
    expect(errorMessageOf(empty, 'fallback')).toBe('fallback');
  });
});