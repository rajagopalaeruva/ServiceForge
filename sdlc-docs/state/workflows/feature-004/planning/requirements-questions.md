# Feature 4 (sla-tracking): requirements questions

Intent: "SLA tracking: a work order shows its SLA deadline and a breached flag."

Intent analysis so far: type = new feature (enhancement of an existing model); scope = multiple components (backend `Job` model, seed data, job JSON, TypeScript `Job` model, possibly the calendar UI); complexity = simple; depth = minimal/standard.

Repo facts that make these questions necessary:
- There is no "work order" class. The closest model is `Job` (`backend/.../model/Job.java`) with `id`, `technicianId`, `customerName`, `startTime`, `endTime`, `status` (`SCHEDULED`, `COMPLETED`, `CANCELLED`). This file assumes "work order" means `Job`.
- `Job` has no creation time, priority, SLA field or completion time, so an SLA deadline cannot be derived without a decision.
- Feature 3 can move a job to `COMPLETED` or `CANCELLED`, but records no time for the change.
- The frontend has no work-order screen. Jobs appear only in the technician calendar, through `TechnicianService.getJobsForTechnician`.

Answer by filling the letter after each `[Answer]:` tag. Choose X and describe if none fits. Say when done. If you reply "accept defaults", the recommended option (marked) is used for every question.

## Question 1
How is a job's SLA deadline determined?

A) Job `startTime` plus a fixed SLA window that is the same for every job (window length is Question 2). Recommended: it needs no new input and no booking API change.
B) The job's `endTime` (the SLA is "finish by the end of the booked slot").
C) A new SLA deadline value supplied per job when it is booked. This changes the booking request and the Feature 1 contract.
X) Other (please describe after [Answer]: tag below)

[Answer]: A (owner replied "accept defaults"; recorded by the assistant on the owner's instruction)

## Question 2
If you chose A in Question 1, how long is the SLA window? (Ignore if you chose B or C.)

A) 4 hours. Recommended.
B) 8 hours
C) 24 hours
X) Other (please describe after [Answer]: tag below)

[Answer]: A (4 hours; owner replied "accept defaults"; recorded by the assistant on the owner's instruction)

## Question 3
When is a job "breached"? No completion time is recorded today.

A) Breached when the current time is after the deadline and the job is `SCHEDULED`. A `COMPLETED` or `CANCELLED` job is never flagged breached. Recommended: it needs no new stored data.
B) Breached when the current time is after the deadline and the job is not `CANCELLED`. A `COMPLETED` job stays flagged, because the deadline is compared with the current time. This is likely to mislead for jobs completed in time.
C) Record a completion time when a job is completed (changes Feature 3 behaviour) and flag a job as breached if it finished, or is still open, after the deadline.
X) Other (please describe after [Answer]: tag below)

[Answer]: A (owner replied "accept defaults"; recorded by the assistant on the owner's instruction)

## Question 4
Where must the deadline and breached flag appear?

A) In the job JSON from the existing endpoints only (backend and TypeScript `Job` model). No screen change. Recommended for minimal scope.
B) In the job JSON and also on the technician calendar screen where jobs are listed.
X) Other (please describe after [Answer]: tag below)

[Answer]: A (owner replied "accept defaults"; recorded by the assistant on the owner's instruction)
