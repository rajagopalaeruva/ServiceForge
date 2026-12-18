export type JobStatus = 'SCHEDULED' | 'COMPLETED' | 'CANCELLED';

export type Priority = 'P1' | 'P2' | 'P3';
export type SlaState = 'MET' | 'BREACHED' | 'AT_RISK' | 'ON_TRACK' | 'NOT_APPLICABLE';

export interface Technician {
  id: number;
  name: string;
  region: string;
}

export interface Job {
  id: number;
  technicianId: number;
  customerName: string;
  /** ISO local date-time string, for example "2026-07-10T09:00:00". Shown as is. */
  startTime: string;
  endTime: string;
  status: JobStatus;
  /** Feature 4 fields, as the API sends them. Optional so older fixtures still compile. */
  priority?: Priority;
  createdAt?: string | null;
  slaDueAt?: string | null;
  slaState?: SlaState | null;
  closedAt?: string | null;
}

export interface BookJobRequest {
  technicianId: number;
  customerName: string;
  startTime: string;
  endTime: string;
  priority?: Priority;
}

export interface Part {
  id: number;
  name: string;
  available: number;
}

export interface ReservationLine {
  partId: number;
  quantity: number;
}

export interface ReserveRequest {
  lines: ReservationLine[];
}

export interface ReserveResult {
  jobId: number;
  reserved: ReservationLine[];
}

/** One editable line of the reserve form. null means "not chosen yet". */
export interface ReservationFormLine {
  partId: number | null;
  quantity: number | null;
}