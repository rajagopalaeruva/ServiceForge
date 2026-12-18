<!-- discovery: discovery-003 -->
# Project overview

Repository ServiceForge, branch `final/discovery-003`, commit `1434933c2f`. Scope: `backend`, `frontend`, `e2e`, `README.md`; 110 tracked files [F-0006].

## Purpose
* The README describes ServiceForge as a Field Service Management platform boilerplate covering work orders, technician scheduling, parts inventory, a customer portal, SLA tracking and mobile dispatch [F-0011].
* The README says Feature 1, the Technician Availability Calendar, ships already built [F-0012].
* In the code, the controllers cover technicians, jobs, parts reservation and job status change [F-0021] [F-0023] [F-0312], and SLA tracking exists on jobs (priority, due time, state) [F-0282] [F-0283] [F-0284]. No code for work orders, a customer portal or mobile dispatch was found; whether those areas are planned or exist elsewhere is Unknown [F-0297].

## What the system does today
* Technicians and their jobs can be listed, and a job can be booked with an optional priority P1, P2 or P3 (P3 when omitted) [F-0021] [F-0279].
* Every job returned by the jobs endpoints carries an SLA state: MET, BREACHED, AT_RISK, ON_TRACK or NOT_APPLICABLE [F-0280] [F-0283] [F-0285].
* A job can be closed as COMPLETED or CANCELLED through a PATCH endpoint [F-0312].
* Parts stock can be listed, and parts can be reserved for a job and read back [F-0023].
* The frontend has a technician calendar screen (job table with an SLA badge, booking form, reservation form) and a stock view screen [F-0253] [F-0254] [F-0256]. It calls five of the eight backend endpoints [F-0252].
* An end-to-end suite of five Playwright spec files exists in `e2e/` [F-0276].
* The README is out of date: it lists three endpoints and says nothing about the next feature exists yet, while the parts, status and SLA features are present [F-0014] [F-0015].

## Architecture in one paragraph
A Spring Boot 4.0.10 backend on Java 21 [F-0009] with port 8080 [F-0018] serves REST endpoints [F-0215], with data held in memory [F-0024] and no database dependency [F-0235]. A React 19 frontend built with Vite and TypeScript [F-0010] [F-0241] runs on the Vite dev server at port 4200 [F-0239] and calls the backend at `http://localhost:8080/api` by default, or at `VITE_API_BASE_URL` when set [F-0246] [F-0263]. The frontend renders two components from one root component and has no router [F-0243] [F-0245].

## How to run
* Backend: `mvn spring-boot:run` from `backend/`, on http://localhost:8080 [F-0233].
* Frontend: `npm install`, then `npm run dev` from `frontend/`, on http://localhost:4200 [F-0233] [F-0239].
* Frontend tests: `npm test` (Vitest) [F-0239] [F-0300].
* End-to-end suite: Playwright config in `e2e/`, Windows/PowerShell only, starting the backend jar and the frontend dev server on its own ports [F-0273] [F-0274]. The command that runs it is Unknown [F-0277].

## Health at this commit
* Backend has 35 test files, of which three are shared helpers [F-0007] [F-0289]. Frontend has seven test files [F-0299]. `e2e/` has five spec files [F-0231] [F-0276].
* The scan fact for the frontend reports 0 test files [F-0008]; that disagrees with the file listing in [F-0299].
* No TODO, FIXME, XXX or HACK marker and no deprecation marker was found in `backend/src` or `frontend/src` [F-0301] [F-0302] [F-0303] [F-0304].

## Unknown
* Owners of modules [F-0042].
* Packaging, deployment and CI [F-0043].
* Required Maven, JDK, Node.js and npm versions [F-0271].
* Support status of the declared versions [F-0272].
* Test coverage as a figure [F-0270].
* How the e2e suite is run [F-0277].
* What 27 of the 35 backend test files assert [F-0290].
* Whether work orders, customer portal and mobile dispatch are planned or exist elsewhere [F-0297].
