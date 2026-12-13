import type { BookJobRequest, Job, Technician } from '../types';
import { request } from './http';

export function getTechnicians(): Promise<Technician[]> {
  return request<Technician[]>('GET', '/technicians');
}

export function getJobsForTechnician(technicianId: number): Promise<Job[]> {
  return request<Job[]>('GET', `/technicians/${technicianId}/jobs`);
}

export function bookJob(body: BookJobRequest): Promise<Job> {
  return request<Job>('POST', '/jobs', body);
}