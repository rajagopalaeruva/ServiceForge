import { describe, expect, it } from 'vitest';
import { canReserve, jobLabel, sortJobsByStart } from './jobs';
import type { Job } from '../types';

const job = (id: number, startTime: string, status: Job['status'] = 'SCHEDULED'): Job => ({
  id, technicianId: 1, customerName: 'C' + id, startTime, endTime: startTime, status,
});

describe('jobs helpers', () => {
  it('sorts by start time string without changing the input', () => {
    const input = [job(2, '2026-07-10T14:00:00'), job(1, '2026-07-10T09:00:00')];
    expect(sortJobsByStart(input).map(j => j.id)).toEqual([1, 2]);
    expect(input.map(j => j.id)).toEqual([2, 1]);
  });
  it('allows reserving only SCHEDULED jobs', () => {
    expect(canReserve(job(1, 'a'))).toBe(true);
    expect(canReserve(job(1, 'a', 'COMPLETED'))).toBe(false);
    expect(canReserve(job(1, 'a', 'CANCELLED'))).toBe(false);
  });
  it('builds the job label used in aria-labels and messages', () => {
    expect(jobLabel(job(3, '2026-07-10T10:00:00'))).toBe('#3 (C3, 2026-07-10T10:00:00)');
  });
});