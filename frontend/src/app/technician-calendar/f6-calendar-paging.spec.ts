import { NO_ERRORS_SCHEMA } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { HttpClientTestingModule, HttpTestingController, TestRequest } from '@angular/common/http/testing';
import { FormsModule } from '@angular/forms';

import { TechnicianCalendarComponent } from './technician-calendar.component';
import { Job, JobStatus } from '../models/job.model';

/**
 * Feature 6: the calendar loads every page of a technician's jobs (FR-21), shows the same jobs
 * as before when they fit on one page (FR-22), and never sends a `status` parameter (FR-36).
 * "Displays" means the content and order of the component's `jobs` array (spec glossary).
 * The HttpClient is the Angular testing double: no real network call is made.
 */

const D = '2040-03-01';

function job(id: number, technicianId: number, customerName: string, startTime: string,
             endTime: string, status: JobStatus = 'SCHEDULED'): Job {
  return { id, technicianId, customerName, startTime, endTime, status };
}

function page(items: Job[], pageIndex: number, totalItems: number, totalPages: number, size = 100) {
  return { items, page: pageIndex, size, totalItems, totalPages };
}

describe('F6_AC_21_two_pages', () => {
  let fixture: ComponentFixture<TechnicianCalendarComponent>;
  let component: TechnicianCalendarComponent;
  let httpMock: HttpTestingController;
  let seen: string[];

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [HttpClientTestingModule, FormsModule],
      declarations: [TechnicianCalendarComponent],
      schemas: [NO_ERRORS_SCHEMA]
    });
    fixture = TestBed.createComponent(TechnicianCalendarComponent);
    component = fixture.componentInstance;
    httpMock = TestBed.inject(HttpTestingController);
    seen = [];
  });

  /** Takes every request that is open now, records its URL and returns the requests. */
  function takeOpen(): TestRequest[] {
    const open = httpMock.match(() => true);
    open.forEach(r => seen.push(r.request.urlWithParams));
    return open;
  }

  function endsWith(req: TestRequest, suffix: string): boolean {
    return req.request.urlWithParams.endsWith(suffix);
  }

  it('F6_AC_21_requests_page0_then_page1_size100_shows_both_pages_and_sends_no_status', () => {
    const page0Jobs = [
      job(101, 2, 'Page Zero A', `${D}T09:00:00`, `${D}T10:00:00`),
      job(102, 2, 'Page Zero B', `${D}T11:00:00`, `${D}T12:00:00`)
    ];
    const page1Jobs = [
      job(201, 2, 'Page One A', `${D}T13:00:00`, `${D}T14:00:00`),
      job(202, 2, 'Page One B', `${D}T15:00:00`, `${D}T16:00:00`, 'COMPLETED')
    ];

    component.selectedTechnicianId = 2;
    component.loadJobs();

    const first = takeOpen();
    expect(first.length).toBe(1);
    expect(endsWith(first[0], '/technicians/2/jobs?page=0&size=100')).toBeTrue();
    first[0].flush(page(page0Jobs, 0, 4, 2));

    const second = takeOpen();
    expect(second.length).toBe(1);
    expect(endsWith(second[0], '/technicians/2/jobs?page=1&size=100')).toBeTrue();
    second[0].flush(page(page1Jobs, 1, 4, 2));

    // No further request after page 1.
    expect(takeOpen().length).toBe(0);
    httpMock.verify();

    expect(seen.length).toBe(2);
    expect(seen[0].endsWith('/technicians/2/jobs?page=0&size=100')).toBeTrue();
    expect(seen[1].endsWith('/technicians/2/jobs?page=1&size=100')).toBeTrue();
    seen.forEach(url => expect(url).not.toContain('status'));

    expect(component.jobs.map(j => j.id)).toEqual([101, 102, 201, 202]);
    expect(component.errorMessage).toBe('');
  });

  it('F6_AC_21_totalPages_changes_between_pages', () => {
    // ADR-023 count rule: the totalPages of page 0 fixes the count (2 requests); a different
    // totalPages on page 1 does not add a request, and no page index >= 2 is requested.
    component.selectedTechnicianId = 2;
    component.loadJobs();

    const first = takeOpen();
    expect(first.length).toBe(1);
    expect(endsWith(first[0], '/technicians/2/jobs?page=0&size=100')).toBeTrue();
    first[0].flush(page([job(101, 2, 'Page Zero', `${D}T09:00:00`, `${D}T10:00:00`)], 0, 3, 2));

    const second = takeOpen();
    expect(second.length).toBe(1);
    expect(endsWith(second[0], '/technicians/2/jobs?page=1&size=100')).toBeTrue();
    // Page 1 reports a larger totalPages (3) than page 0 did (2).
    second[0].flush(page([job(201, 2, 'Page One', `${D}T11:00:00`, `${D}T12:00:00`)], 1, 3, 3));

    expect(takeOpen().length).toBe(0);
    httpMock.verify();

    expect(seen.length).toBe(2);
    seen.forEach(url => expect(url).not.toContain('page=2'));
    expect(component.jobs.map(j => j.id)).toEqual([101, 201]);
    expect(component.errorMessage).toBe('');
  });
});

describe('F6_AC_22_one_page', () => {
  let fixture: ComponentFixture<TechnicianCalendarComponent>;
  let component: TechnicianCalendarComponent;
  let httpMock: HttpTestingController;
  let seen: string[];

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [HttpClientTestingModule, FormsModule],
      declarations: [TechnicianCalendarComponent],
      schemas: [NO_ERRORS_SCHEMA]
    });
    fixture = TestBed.createComponent(TechnicianCalendarComponent);
    component = fixture.componentInstance;
    httpMock = TestBed.inject(HttpTestingController);
    seen = [];
  });

  function takeOpen(): TestRequest[] {
    const open = httpMock.match(() => true);
    open.forEach(r => seen.push(r.request.urlWithParams));
    return open;
  }

  it('F6_AC_22_technician1_one_request_no_status_job1_then_job2_and_any_status_shown', () => {
    // AC-3 fixed values for technician 1 (D = the seed date), plus a COMPLETED and a CANCELLED
    // job in the double's response: the calendar sends no status, so all of them are shown.
    const job1 = job(1, 1, 'Acme Corp', `${D}T09:00:00`, `${D}T11:00:00`);
    const job2 = job(2, 1, 'Northwind Traders', `${D}T14:00:00`, `${D}T15:30:00`);
    const done = job(8, 1, 'Done Customer', `${D}T16:00:00`, `${D}T16:30:00`, 'COMPLETED');
    const cancelled = job(9, 1, 'Cancelled Customer', `${D}T17:00:00`, `${D}T17:30:00`, 'CANCELLED');

    component.selectTechnician(1);

    const first = takeOpen();
    expect(first.length).toBe(1);
    expect(endsWith(first[0], '/technicians/1/jobs?page=0&size=100')).toBeTrue();
    first[0].flush(page([job1, job2, done, cancelled], 0, 4, 1));

    expect(takeOpen().length).toBe(0);
    httpMock.verify();

    expect(seen.length).toBe(1);
    expect(seen[0]).not.toContain('status');

    expect(component.jobs.length).toBe(4);
    expect(component.jobs[0].id).toBe(1);
    expect(component.jobs[0].startTime).toBe(`${D}T09:00:00`);
    expect(component.jobs[0].endTime).toBe(`${D}T11:00:00`);
    expect(component.jobs[1].id).toBe(2);
    expect(component.jobs[1].startTime).toBe(`${D}T14:00:00`);
    expect(component.jobs[1].endTime).toBe(`${D}T15:30:00`);
    expect(component.jobs.slice(2).map(j => j.status)).toEqual(['COMPLETED', 'CANCELLED']);
    expect(component.errorMessage).toBe('');

    function endsWith(req: TestRequest, suffix: string): boolean {
      return req.request.urlWithParams.endsWith(suffix);
    }
  });

  it('F6_AC_22_technician_with_no_jobs_makes_exactly_one_request_and_shows_no_jobs', () => {
    // ADR-023 DR-7: totalPages is 0 (FR-6) but page 0 is still requested: exactly one request.
    component.selectTechnician(3);

    const first = takeOpen();
    expect(first.length).toBe(1);
    expect(first[0].request.urlWithParams.endsWith('/technicians/3/jobs?page=0&size=100')).toBeTrue();
    first[0].flush(page([], 0, 0, 0));

    expect(takeOpen().length).toBe(0);
    httpMock.verify();

    expect(seen.length).toBe(1);
    expect(seen[0]).not.toContain('status');
    expect(component.jobs).toEqual([]);
    expect(component.errorMessage).toBe('');
  });
});
