import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import TechnicianCalendar from './TechnicianCalendar';
import * as techApi from '../services/technicianService';
import * as partsApi from '../services/partsService';
import { bookJob as realBookJob } from '../services/technicianService';
import type { Job } from '../types';

vi.mock('../services/technicianService');
vi.mock('../services/partsService');

const techs = [{ id: 1, name: 'Jordan Reyes', region: 'North' }];
const sla = (id: number, name: string, start: string, extra: Partial<Job>): Job => ({
  id, technicianId: 1, customerName: name, startTime: start,
  endTime: start.replace('T09', 'T11'), status: 'SCHEDULED', ...extra,
});
const breached = sla(1, 'Late Co', '2026-12-18T09:00:00',
  { priority: 'P1', slaState: 'BREACHED', slaDueAt: '2026-12-18T10:00:00', createdAt: '2026-12-17T09:00:00' });
const atRisk = sla(2, 'Risky Co', '2026-12-19T09:00:00',
  { priority: 'P2', slaState: 'AT_RISK', slaDueAt: '2026-12-21T17:00:00' });
const onTrack = sla(3, 'Fine Co', '2026-12-20T09:00:00',
  { priority: 'P3', slaState: 'ON_TRACK', slaDueAt: '2026-12-24T09:00:00' });
const oldJob = sla(4, 'Old Co', '2026-12-21T09:00:00', {});

const jobsFor = vi.mocked(techApi.getJobsForTechnician);

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(techApi.getTechnicians).mockResolvedValue(techs);
  jobsFor.mockResolvedValue([breached, atRisk, onTrack, oldJob]);
  vi.mocked(partsApi.getParts).mockResolvedValue([]);
});

async function openCalendar() {
  const user = userEvent.setup();
  render(<TechnicianCalendar onReserved={vi.fn()} />);
  await screen.findByText('Late Co');
  return user;
}

const rowOf = (name: string) => screen.getByText(name).closest('tr') as HTMLElement;

describe('calendar SLA badge', () => {
  it('F4_AC_23_ each job row shows its priority and slaState text', async () => {
    await openCalendar();
    const b = within(rowOf('Late Co')).getByTestId('sla-badge');
    expect(b.textContent).toContain('P1');
    expect(b.textContent).toContain('BREACHED');
    expect(within(rowOf('Risky Co')).getByTestId('sla-badge').textContent).toContain('P2 AT_RISK');
    expect(within(rowOf('Fine Co')).getByTestId('sla-badge').textContent).toContain('P3 ON_TRACK');
  });

  it('F4_AC_24_ the badge hover text of a job with slaDueAt 2026-12-18T10:00:00 contains 2026-12-18 10:00', async () => {
    await openCalendar();
    expect(within(rowOf('Late Co')).getByTestId('sla-badge').getAttribute('title')).toContain('2026-12-18 10:00');
    expect(within(rowOf('Risky Co')).getByTestId('sla-badge').getAttribute('title')).toContain('2026-12-21 17:00');
  });

  it('F4_AC_25_ BREACHED, AT_RISK and ON_TRACK badges differ in text and symbol in the calendar', async () => {
    await openCalendar();
    const texts = ['Late Co', 'Risky Co', 'Fine Co']
      .map(n => within(rowOf(n)).getByTestId('sla-badge').textContent ?? '');
    expect(new Set(texts).size).toBe(3);
    const symbols = texts.map(t => t.replace(/P\d/, '').replace(/BREACHED|AT_RISK|ON_TRACK/, '').trim());
    for (const s of symbols) expect(s.length).toBeGreaterThan(0);
    expect(new Set(symbols).size).toBe(3);
  });

  it('F4_NFR_3_ the calendar badges carry a symbol as well as text', async () => {
    await openCalendar();
    for (const n of ['Late Co', 'Risky Co']) {
      const t = within(rowOf(n)).getByTestId('sla-badge').textContent ?? '';
      expect(t.replace(/P\d/, '').replace(/BREACHED|AT_RISK/, '').trim().length).toBeGreaterThan(0);
    }
  });

  it('F4_AC_23_ a job without SLA fields still renders its row, with no badge', async () => {
    await openCalendar();
    expect(within(rowOf('Old Co')).queryByTestId('sla-badge')).toBeNull();
    expect(within(rowOf('Old Co')).getByText('SCHEDULED')).toBeTruthy();
  });
});

describe('booking form priority', () => {
  it('F4_AC_26_ the priority select has options P1, P2, P3 with P3 selected on first render', async () => {
    await openCalendar();
    const select = screen.getByLabelText('Priority') as HTMLSelectElement;
    const options = within(select).getAllByRole('option').map(o => (o as HTMLOptionElement).value);
    expect(options).toEqual(['P1', 'P2', 'P3']);
    expect(select.value).toBe('P3');
    expect((within(select).getByRole('option', { name: 'P3' }) as HTMLOptionElement).selected).toBe(true);
  });

  it('F4_AC_27_ submitting with P1 selected sends priority P1', async () => {
    vi.mocked(techApi.bookJob).mockResolvedValue(breached);
    const user = await openCalendar();
    await user.type(screen.getByLabelText('Customer name'), 'P1 Customer');
    await user.type(screen.getByLabelText('Start time'), '2026-12-30T10:00');
    await user.type(screen.getByLabelText('End time'), '2026-12-30T11:00');
    await user.selectOptions(screen.getByLabelText('Priority'), 'P1');
    await user.click(screen.getByRole('button', { name: 'Book job' }));
    await vi.waitFor(() => expect(techApi.bookJob).toHaveBeenCalledTimes(1));
    expect(vi.mocked(techApi.bookJob).mock.calls[0][0]).toMatchObject({
      technicianId: 1, customerName: 'P1 Customer', priority: 'P1',
    });
  });

  it('F4_AC_27_ the request body sent to the server contains "priority":"P1" (fetch stubbed)', async () => {
    const actual = await vi.importActual<typeof import('../services/technicianService')>(
      '../services/technicianService');
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 201, json: async () => breached });
    vi.stubGlobal('fetch', fetchMock);
    try {
      await actual.bookJob({
        technicianId: 1, customerName: 'X', startTime: '2026-12-30T10:00', endTime: '2026-12-30T11:00',
        priority: 'P1',
      });
      expect(fetchMock).toHaveBeenCalledTimes(1);
      const init = fetchMock.mock.calls[0][1] as RequestInit;
      expect(String(init.body)).toContain('"priority":"P1"');
    } finally {
      vi.unstubAllGlobals();
    }
    expect(realBookJob).toBeDefined();
  });
});