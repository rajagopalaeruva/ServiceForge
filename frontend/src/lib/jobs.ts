import type { Job } from '../types';

export function sortJobsByStart(jobs: Job[]): Job[] {
  return [...jobs].sort((a, b) => a.startTime.localeCompare(b.startTime));
}

export function canReserve(job: Job): boolean {
  return job.status === 'SCHEDULED';
}

export function jobLabel(job: Job): string {
  return '#' + job.id + ' (' + job.customerName + ', ' + job.startTime + ')';
}

/** Shows an API local date-time ("2026-12-18T10:00:00") as "YYYY-MM-DD HH:mm". No zone conversion, no rule. */
export function formatDue(slaDueAt: string | null | undefined): string {
  return slaDueAt ? slaDueAt.slice(0, 16).replace('T', ' ') : '';
}
