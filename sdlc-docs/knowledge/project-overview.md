<!-- discovery: discovery-004 -->
# Project overview

Repository ServiceForge, branch `final/discovery-004`, commit `e38fa3757a`. Scope: `backend`, `frontend`, `e2e`, `README.md`; 110 tracked files [F-0006].

## Purpose
* The README describes ServiceForge as a Field Service Management platform boilerplate covering work orders, technician scheduling, parts inventory, a customer portal, SLA tracking and mobile dispatch [F-0011].
* The README says Feature 1, the Technician Availability Calendar, ships already built [F-0012].
* The README still names only Feature 1 and its three endpoints [F-0014]. It is out of date: the code also has parts reservation, job status change and SLA tracking [F-0015] [F-0273].
* In the code, the controllers cover technicians, jobs, parts reservation and job status change, and the model computes an SLA state per job [F-0273]. No backend class or frontend component addresses work orders, a customer portal or mobile dispatch; whether those areas are planned or exist elsewhere is Unknown [F-0273].

## What the system does today
* Technicians and their jobs can be listed, and a job can be booked with an optional priority P1, P2 or P3 (default P3) [F-0021] [F-0275] [F-0276].
* A job can be closed as COMPLETED or CANCELLED through a PATCH endpoint, which also records when it was closed [F-0288] [F-0289].
* Every job in a response carries an SLA state: MET, BREACHED, AT_RISK, ON_TRACK or NOT_APPLICABLE, derived from its priority, due time and close time [F-0284] [F-0285] [F-0286].
* Parts stock can be listed, and parts can be reserved for a job and read back [F-0023].
* The frontend has a technician calendar screen with a booking form, an SLA badge and a parts reservation form, and a stock view screen [F-0267] [F-0270] [F-0269].
* The frontend calls five of the eight backend endpoints; it does not call GET /api/technicians/{id}, GET /api/jobs/{jobId}/reservations or the PATCH status endpoint [F-0254] [F-0253].

## Architecture in one paragraph
A Spring Boot backend [F-0009] [F-0016] on port 8080 [F-0018] serves eight REST endpoints [F-0215], keeps its data in memory [F-0024] and has no database dependency [F-0234]. A React frontend, started with the Vite dev server on port 4200 [F-0243] [F-0257], renders one page with two screens and no router [F-0244] [F-0247], and calls the backend at `http://localhost:8080/api` unless VITE_API_BASE_URL says otherwise [F-0246]. An e2e folder holds Playwright specs that run the backend jar and the frontend on other ports [F-0238] [F-0239]. Details: [F-0297] [F-0296].

## How to run
* Backend: `mvn spring-boot:run` from `backend/`, on http://localhost:8080 [F-0233].
* Frontend: `npm install`, then `npm run dev` from `frontend/`, on http://localhost:4200 [F-0233] [F-0257].
* End-to-end runs use port 18080 for the backend; they were not run in this refresh [F-0238] [F-0300].

## Health at this commit
* Backend has 35 test files [F-0007] [F-0290]. Frontend has 7 test files [F-0008] [F-0266]. e2e has 5 test files [F-0231].
* Whether any of them pass at this commit is Unknown [F-0300]. What the tests assert is Unknown [F-0305].
* No coverage tool is configured [F-0145] [F-0258].

## Gaps in the repository's own text
* The README run section is current for both parts [F-0233], but its feature list and endpoint list are not [F-0015].
* `application.properties` still comments the CORS property as for another frontend framework's dev server [F-0299].
* The code comments cite `pipeline/` paths that no longer exist [F-0292].

## Unknown
* Owners of modules [F-0042].
* Packaging, deployment and CI [F-0043].
* Required Node.js version [F-0301].
* Test results at this commit [F-0300] and test contents [F-0305].
* Support status of the current framework and tool versions [F-0306].
* Whether work orders, customer portal and mobile dispatch are planned or exist elsewhere [F-0273].
