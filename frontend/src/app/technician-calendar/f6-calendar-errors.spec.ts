import { NO_ERRORS_SCHEMA } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { HttpClientTestingModule, HttpTestingController, TestRequest } from '@angular/common/http/testing';
import { FormsModule } from '@angular/forms';

import { TechnicianCalendarComponent } from './technician-calendar.component';
import { Job, JobStatus } from '../models/job.model';

/**
 * Feature 6: a failed request for any page of a technician's jobs shows no jobs and the message
 * "Could not load jobs." (FR-25, AC-31, AC-32), and the message is cleared by selectTechnician()
 * and by the next successful load (AC-33).
 * The HttpClient is the Angular testing double: no real network call is made.
 */

const D = '2040-03-01';
const MESSAGE = 'Could not load jobs.';

function job(id: number, technicianId: number, customerName: string, startTime: string,
             endTime: string, status: JobStatus = 'SCHEDULED'): Job {
  return { id, technicianId, customerName, startTime, endTime, status };
}

function page(items: Job[], pageIndex: number, totalItems: number, totalPages: number, size = 100) {
  return { items, page: pageIndex, size, totalItems, totalPages };
}

function setup() {
  TestBed.configureTestingModule({
    imports: [HttpClientTestingModule, FormsModule],
    declarations: [TechnicianCalendarComponent],
    schemas: [NO_ERRORS_SCHEMA]
  });
  const fixture: ComponentFixture<TechnicianCalendarComponent> =
    TestBed.createComponent(TechnicianCalendarComponent);
  return {
    component: fixture.componentInstance,
    httpMock: TestBed.inject(HttpTestingController)
  };
}

/** Takes every request that is open now and returns it. */
function takeOpen(httpMock: HttpTestingController): TestRequest[] {
  return httpMock.match(() => true);
}

function fail(req: TestRequest): void {
  req.flush({ message: 'boom' }, { status: 500, statusText: 'Server Error' });
}

function endsWith(req: TestRequest, suffix: string): boolean {
  return req.request.urlWithParams.endsWith(suffix);
}

describe('F6_AC_31_page1_fails', () => {
  let component: TechnicianCalendarComponent;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    ({ component, httpMock } = setup());
  });

  it('F6_AC_31_page1_error_shows_no_jobs_not_even_page0_and_shows_message', () => {
    component.selectedTechnicianId = 2;
    component.loadJobs();

    const first = takeOpen(httpMock);
    expect(first.length).toBe(1);
    expect(endsWith(first[0], '/technicians/2/jobs?page=0&size=100')).toBeTrue();
    first[0].flush(page([
      job(101, 2, 'Page Zero A', `${D}T09:00:00`, `${D}T10:00:00`),
      job(102, 2, 'Page Zero B', `${D}T11:00:00`, `${D}T12:00:00`)
    ], 0, 3, 2));

    const second = takeOpen(httpMock);
    expect(second.length).toBe(1);
    expect(endsWith(second[0], '/technicians/2/jobs?page=1&size=100')).toBeTrue();
    fail(second[0]);

    expect(takeOpen(httpMock).length).toBe(0);
    httpMock.verify();

    expect(component.jobs).toEqual([]);
    expect(component.errorMessage).toBe(MESSAGE);
  });
});

describe('F6_AC_32_page0_fails', () => {
  let component: TechnicianCalendarComponent;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    ({ component, httpMock } = setup());
  });

  it('F6_AC_32_page0_error_shows_no_jobs_shows_message_and_makes_no_further_request', () => {
    component.selectedTechnicianId = 2;
    component.loadJobs();

    const first = takeOpen(httpMock);
    expect(first.length).toBe(1);
    expect(endsWith(first[0], '/technicians/2/jobs?page=0&size=100')).toBeTrue();
    fail(first[0]);

    expect(takeOpen(httpMock).length).toBe(0);
    httpMock.verify();

    expect(component.jobs).toEqual([]);
    expect(component.errorMessage).toBe(MESSAGE);
  });
});

describe('F6_AC_33_message_cleared', () => {
  let component: TechnicianCalendarComponent;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    ({ component, httpMock } = setup());
  });

  /** Brings the component to the state "load failed, message shown". */
  function failFirstLoad(): void {
    component.selectedTechnicianId = 2;
    component.loadJobs();
    const open = takeOpen(httpMock);
    expect(open.length).toBe(1);
    fail(open[0]);
    expect(component.errorMessage).toBe(MESSAGE);
    expect(component.jobs).toEqual([]);
  }

  it('F6_AC_33_next_successful_load_clears_message_and_holds_that_loads_jobs', () => {
    failFirstLoad();

    component.loadJobs();
    const open = takeOpen(httpMock);
    expect(open.length).toBe(1);
    expect(endsWith(open[0], '/technicians/2/jobs?page=0&size=100')).toBeTrue();
    open[0].flush(page([
      job(301, 2, 'Recovered A', `${D}T09:00:00`, `${D}T10:00:00`),
      job(302, 2, 'Recovered B', `${D}T11:00:00`, `${D}T12:00:00`)
    ], 0, 2, 1));

    expect(takeOpen(httpMock).length).toBe(0);
    httpMock.verify();

    expect(component.errorMessage).toBe('');
    expect(component.jobs.map(j => j.id)).toEqual([301, 302]);
  });

  it('F6_AC_33_selectTechnician_clears_message_before_the_result_returns', () => {
    failFirstLoad();

    component.selectTechnician(1);

    // The load result has not returned yet: its request is still open.
    const open = takeOpen(httpMock);
    expect(open.length).toBe(1);
    expect(endsWith(open[0], '/technicians/1/jobs?page=0&size=100')).toBeTrue();
    expect(component.errorMessage).toBe('');

    // Answer it so no request stays open.
    open[0].flush(page([], 0, 0, 0));
    httpMock.verify();
    expect(component.errorMessage).toBe('');
  });
});
