import type { Part, ReserveRequest, ReserveResult } from '../types';
import { request } from './http';

export function getParts(): Promise<Part[]> {
  return request<Part[]>('GET', '/parts');
}

export function reserveParts(jobId: number, body: ReserveRequest): Promise<ReserveResult> {
  return request<ReserveResult>('POST', `/jobs/${jobId}/reservations`, body);
}