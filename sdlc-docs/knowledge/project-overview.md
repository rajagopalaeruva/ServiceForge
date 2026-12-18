<!-- discovery: discovery-002 -->
# Project overview

Repository ServiceForge, branch `demo/discovery-rescan`, commit `79d4ec08c5`. Scope: `backend`, `frontend`, `README.md`; 76 tracked files [F-0006].

## Purpose
* The README describes ServiceForge as a Field Service Management platform boilerplate covering work orders, technician scheduling, parts inventory, a customer portal, SLA tracking and mobile dispatch [F-0011].
* The README says Feature 1, the Technician Availability Calendar, ships already built [F-0012].
* The README names only Feature 1 as built [F-0012]. In the code, the controllers cover technicians, jobs, parts reservation and job status change [F-0021] [F-0022] [F-0023] [F-0206]. No backend class or frontend component addresses work orders, a customer portal, SLA tracking or mobile dispatch; whether those areas are planned or exist elsewhere is Unknown [F-0048].

## What the system does today
* Technicians and their jobs can be listed, and a job can be booked [F-0021] [F-0022].
* A job can be closed as COMPLETED or CANCELLED through a PATCH endpoint [F-0206].
* Parts stock can be listed, and parts can be reserved for a job and read back [F-0023].
* The frontend has a technician calendar screen and a stock view screen [F-0038].
* The README is out of date: it lists three endpoints and says nothing about the next feature exists yet, while the parts endpoints are present [F-0014] [F-0015].

## Architecture in one paragraph
A Spring Boot [F-0009] [F-0016] backend on port 8080 [F-0018] that serves REST endpoints [F-0021] [F-0022] [F-0023] [F-0206], with data held in memory [F-0024], and an Angular frontend that calls it at `http://localhost:8080/api` [F-0033]. The frontend is one bootstrapped root component with two screen components and no router module [F-0031] [F-0032]. The backend has no database dependency [F-0028].

## How to run
* Backend: `mvn spring-boot:run` from `backend/`, on http://localhost:8080 [F-0013].
* Frontend: `npm install`, then `npm start` from `frontend/`, on http://localhost:4200 [F-0013] [F-0037].

## Health at this commit
* Backend has 25 test files [F-0007] [F-0207]. Frontend has none [F-0008].

## Unknown
* Owners of modules [F-0042].
* Packaging, deployment and CI [F-0043].
* Required Node.js version [F-0045].
* Whether work orders, customer portal, SLA tracking and mobile dispatch are planned or exist elsewhere [F-0048].
