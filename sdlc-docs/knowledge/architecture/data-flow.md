<!-- discovery: discovery-003 -->
# Data flow

As built at commit 1434933c2f331fafdbbf54d05ca6c1669e0e2894. Flows are **Inferred** from reading; none was run. Runtime behaviour that only a run would show is Unknown.

## Storage
All data lives in `MockDataStore`: technicians and jobs in lists, part names and availability in two sorted maps, reservations in a map keyed by job id [F-0092][F-0096]. It is lost on restart and not shared between instances [F-0125]. Relations are by id and checked in service code [F-0203]. Job ids come from a counter that starts at 1 [F-0093]. After startup, job data changes only through `bookJob` (adds) and `changeJobStatus` (status and `closedAt`); stock changes only by `applyReservation` [F-0327].

## Startup
Spring Boot starts `ServiceForgeApplication`, creates `MockDataStore`, and its `@PostConstruct` `seed()` loads three technicians, three jobs and the five-part catalogue; reservations start empty [F-0121]. Each seeded job has priority P3, `createdAt` one day before its start, the P3 due time, and `closedAt` null [F-0323][F-0309]. `ClockConfig` provides the one `Clock` [F-0286]. Seeded job dates are the day the app starts [F-0100].

## Booking (POST /api/jobs)
```mermaid
flowchart LR
  A["useTechnicianCalendar.bookJob [F-0259]"] -->|"F-0250"| B["technicianService POST /jobs"]
  B -->|"F-0279"| C["JobController.bookJob"]
  C -->|"F-0319"| D["TechnicianAvailabilityService.bookJob"]
  D -->|"F-0319"| E["MockDataStore.save"]
  C -->|"F-0285"| F["SlaJobMapper.toView"]
```
The controller reads priority (missing gives P3; only exact `P1`, `P2`, `P3`) [F-0279]. The service checks technician, then time range, then conflict with the 45-minute buffer, then sets `createdAt` from the clock, `slaDueAt` from `SlaCalculator.dueAt`, status SCHEDULED, `closedAt` null, and saves [F-0319][F-0065][F-0064][F-0282]. Response is 201 with the job including `slaState`, or an `ApiError` for 400, 404 or 409 [F-0279][F-0284]. On success the hook clears the form and reloads the technician's jobs [F-0259]. No lock covers booking [F-0066].

## Reservation (POST /api/jobs/{jobId}/reservations)
`useTechnicianCalendar.confirmReservation`, then `partsService.reserveParts`, then `PartsController.reserve`, then `PartsReservationService.reserve` under its `ReentrantLock` (validate in a fixed order), then one `MockDataStore.applyReservation` that lowers stock; on success the hook calls `onReserved`, `App` raises `stockReload` and `StockView` reloads the parts [F-0260][F-0086][F-0089][F-0243]. Response is 201 with a `ReservationResult` [F-0054]; failures are 400, 404 or 409 [F-0055].

## Job status change (PATCH /api/jobs/{jobId}/status)
`JobStatusController.changeStatus` accepts only `COMPLETED` or `CANCELLED` [F-0312], calls `PartsReservationService.changeJobStatus` under the same lock, which rejects an unknown job (404) and a job that is not SCHEDULED (409), sets `closedAt` from the clock, then the status [F-0313]. The job is returned through `SlaJobMapper`, so the body has `slaState` [F-0312]. A closed job cannot be reopened [F-0314]. No frontend source calls this endpoint [F-0252]. Whether a browser at `http://localhost:4200` could send it is Unknown [F-0229].

## SLA calculation
Due time depends on priority: P1 plus 4 hours, P2 8 business hours, P3 3 business days; holidays are not considered [F-0282]. `slaState` is derived on read, from the clock for a SCHEDULED job and from `closedAt` for a closed job; CANCELLED gives NOT_APPLICABLE [F-0283][F-0284]. `SlaJobMapper` writes nothing and takes no lock [F-0284]. The frontend shows it in `SlaBadge` [F-0256].

## Reads
Technician list and a technician's jobs go from `useTechnicianCalendar` through `technicianService` and `TechnicianController` to `TechnicianAvailabilityService` and `MockDataStore`; jobs pass through `SlaJobMapper` and the list is not paged [F-0261][F-0280]. `GET /api/parts` has two callers, `useStock` and the hook's `startReserve`, and is served by `PartsController.listParts` from a store snapshot [F-0261][F-0053][F-0087]. `GET /api/technicians/{id}` and `GET /api/jobs/{jobId}/reservations` have no frontend caller [F-0252].

## Errors
A service throws `NotFoundException`, `ConflictException` or `InvalidRequestException`; `ApiExceptionHandler` returns 404, 409 or 400 with an `ApiError`; `JobController` and `TechnicianController` still build their own 404 and 409 [F-0262][F-0063]. In the frontend `request()` throws `ApiRequestError` for a non-2xx answer and the hooks show `errorMessageOf(err, fallback)`; a failed jobs or technician load shows nothing [F-0262][F-0247][F-0248]. Two failures have no handler (`IllegalArgumentException` in `reserve`, `IllegalStateException` in `applyReservation`); both are expected to be unreachable when validation passes, and the actual body is Unknown [F-0132][F-0102]. Wrong method, wrong media type and unknown route are not handled by the advice [F-0059].

## Unknown
* Latency, throughput and behaviour under contention or concurrent bookings [F-0128].
* JSON text of the date-time fields in responses [F-0324].
* Whether the e2e flows exercise the status change [F-0329].
