import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { EMPTY, Observable, defer } from 'rxjs';
import { expand, map, toArray } from 'rxjs/operators';
import { environment } from '../../environments/environment';
import { Technician } from '../models/technician.model';
import { Job, BookJobRequest } from '../models/job.model';
import { PageResponse } from '../models/page.model';

const JOBS_PAGE_SIZE = 100;

@Injectable({ providedIn: 'root' })
export class TechnicianService {

  private readonly baseUrl = environment.apiBaseUrl;

  constructor(private http: HttpClient) {}

  getTechnicians(): Observable<Technician[]> {
    return this.http.get<Technician[]>(`${this.baseUrl}/technicians`);
  }

  /** One page of a technician's jobs. Sends page and size only, never status (FR-36). */
  getJobsPage(technicianId: number, page: number, size: number): Observable<PageResponse<Job>> {
    return this.http.get<PageResponse<Job>>(
      `${this.baseUrl}/technicians/${technicianId}/jobs?page=${page}&size=${size}`);
  }

  /**
   * All jobs of a technician (ADR-023): page 0 with size 100, then the next pages one after
   * another. Page 0's totalPages fixes the count (requests = max(1, totalPages)); a later
   * different totalPages is ignored. Any failed request ends the stream with an error and
   * no partial result is emitted.
   */
  getJobsForTechnician(technicianId: number): Observable<Job[]> {
    return defer(() => {
      let next = 0;
      let count = 1;
      return this.getJobsPage(technicianId, 0, JOBS_PAGE_SIZE).pipe(
        expand(response => {
          if (next === 0) {
            count = Math.max(1, response.totalPages);
          }
          next++;
          return next < count ? this.getJobsPage(technicianId, next, JOBS_PAGE_SIZE) : EMPTY;
        }),
        toArray(),
        map(pages => pages.reduce((all: Job[], p) => all.concat(p.items), []))
      );
    });
  }

  bookJob(request: BookJobRequest): Observable<Job> {
    return this.http.post<Job>(`${this.baseUrl}/jobs`, request);
  }
}
