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