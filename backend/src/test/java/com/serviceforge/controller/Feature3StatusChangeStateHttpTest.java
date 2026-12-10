package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.serviceforge.model.JobStatus;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.web.servlet.MvcResult;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Callable;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;

/**
 * Independent HTTP tests, Feature 3, task T-5: state, conflict, concurrency and reservations.
 * Written from the spec 1.1, ADR-016 and plan sections 2.1 and 2.2 only.
 *
 * Each test starts from a fresh application context (plan 2.2, State). The extra property gives
 * this class its own context cache key. Seed (A-1): parts 1..5 = 12, 25, 6, 3, 0.
 */
@SpringBootTest(properties = "serviceforge.test.suite=f3-t5")
@AutoConfigureMockMvc
@DirtiesContext(classMode = DirtiesContext.ClassMode.AFTER_EACH_TEST_METHOD)
class Feature3StatusChangeStateHttpTest extends Feature3HttpSupport {

    private static final LocalDateTime DAY = LocalDateTime.of(2032, 3, 1, 8, 0);

    // ---------------------------------------------------------------- helpers

    private void assertConflictNaming(MvcResult r, long jobId, String currentStatus) throws Exception {
        String message = assertApiError(r, 409);
        assertTrue(message.contains(String.valueOf(jobId)), "message should name job " + jobId + ": " + message);
        assertTrue(message.contains(currentStatus), "message should name " + currentStatus + ": " + message);
    }

    /** A job already in a closed status, a request with the target: 409, nothing changes. */
    private void assertClosedJobRejects(JobStatus current, String target) throws Exception {
        long id = newJob(current);
        JsonNode before = jobFromListing(TECH, id);
        int jobsBefore = totalJobs();

        MvcResult r = patchStatus(id, target);

        assertConflictNaming(r, id, current.name());
        assertEquals(before, jobFromListing(TECH, id), "job must be unchanged");
        assertEquals(jobsBefore, totalJobs(), "number of jobs");
        assertSeedStock();
    }

    /** AC-13 and AC-27: a reservation sent after the 200 gets 409; stock and reservations unchanged. */
    private void assertReservationAfterChangeRejected(String target) throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        assertEquals(200, code(patchStatus(id, target)));
        Map<Integer, Integer> stockBefore = stock();
        Map<Integer, Integer> reservationsBefore = reservations(id);

        MvcResult r = reserve(id, 2, 1);

        assertApiError(r, 409);
        assertEquals(stockBefore, stock(), "stock must be unchanged");
        assertEquals(reservationsBefore, reservations(id), "reservations must be unchanged");
        assertEquals(target, statusOf(TECH, id));
    }

    /** AC-11: reservations made before the change are kept and the stock does not move. */
    private void assertReservationsKeptAcrossChange() throws Exception {
        long j = newJob(TECH, DAY, DAY.plusHours(1), JobStatus.SCHEDULED);
        long k = newJob(TECH, DAY.plusDays(1), DAY.plusDays(1).plusHours(1), JobStatus.SCHEDULED);
        assertEquals(201, code(reserve(j, 1, 2)));
        assertEquals(201, code(reserve(k, 2, 3)));
        Map<Integer, Integer> stockBefore = stock();
        assertEquals(10, stockBefore.get(1), "part 1 after reserving 2");
        assertEquals(22, stockBefore.get(2), "part 2 after reserving 3");

        assertEquals(200, code(patchStatus(j, "CANCELLED")));
        assertEquals(Map.of(1, 2), reservations(j));
        assertEquals(stockBefore, stock(), "stock after cancelling J");

        assertEquals(200, code(patchStatus(k, "COMPLETED")));
        assertEquals(Map.of(2, 3), reservations(k));
        assertEquals(Map.of(1, 2), reservations(j));
        assertEquals(stockBefore, stock(), "stock after completing K");
    }

    /** Rejections change nothing (FR-8) for the 409 family: AC-3 to AC-5, AC-17 and AC-18. */
    private void assertRejectionsChangeNothing() throws Exception {
        long completed = newJob(JobStatus.COMPLETED);
        long cancelled = newJob(JobStatus.CANCELLED);
        JsonNode c1 = jobFromListing(TECH, completed);
        JsonNode c2 = jobFromListing(TECH, cancelled);
        int jobsBefore = totalJobs();
        assertEquals(409, code(patchStatus(completed, "CANCELLED")));
        assertEquals(409, code(patchStatus(completed, "COMPLETED")));
        assertEquals(409, code(patchStatus(cancelled, "COMPLETED")));
        assertEquals(409, code(patchStatus(cancelled, "CANCELLED")));
        assertEquals(404, code(patchStatus(9999, "COMPLETED")));
        assertEquals(c1, jobFromListing(TECH, completed));
        assertEquals(c2, jobFromListing(TECH, cancelled));
        assertEquals(jobsBefore, totalJobs());
        assertSeedStock();
    }

    /**
     * AC-14 and the NFR-3 invariant: {@code jobCount} jobs, each holding one reservation of 1 unit
     * of part 2 before the race; then two concurrent requests per job (COMPLETED and CANCELLED)
     * released together. Asserts one 200 and one 409 per job, the final status equal to the 200
     * target, and afterwards the stock invariant and each job's reservations.
     */
    private void runRaceAndAssert(int jobCount) throws Exception {
        List<Long> ids = new ArrayList<>();
        for (int i = 0; i < jobCount; i++) {
            LocalDateTime start = DAY.plusDays(i);
            ids.add(newJob(TECH, start, start.plusHours(1), JobStatus.SCHEDULED));
        }
        for (long id : ids) {
            assertEquals(201, code(reserve(id, 2, 1)), "reservation before the race for job " + id);
        }
        assertEquals(SEED[1] - jobCount, stock().get(2), "part 2 before the race");
        Map<Integer, Integer> stockBefore = stock();

        List<Callable<Integer>> tasks = new ArrayList<>();
        for (long id : ids) {
            tasks.add(() -> code(patchStatus(id, "COMPLETED")));
            tasks.add(() -> code(patchStatus(id, "CANCELLED")));
        }
        List<Integer> codes = raceAll(tasks);

        int granted = 0;
        int rejected = 0;
        for (int i = 0; i < jobCount; i++) {
            int completedCode = codes.get(2 * i);
            int cancelledCode = codes.get(2 * i + 1);
            long id = ids.get(i);
            boolean oneEach = (completedCode == 200 && cancelledCode == 409)
                    || (completedCode == 409 && cancelledCode == 200);
            assertTrue(oneEach, "job " + id + ": expected one 200 and one 409 but got COMPLETED="
                    + completedCode + ", CANCELLED=" + cancelledCode);
            granted++;
            rejected++;
            String winner = completedCode == 200 ? "COMPLETED" : "CANCELLED";
            assertEquals(winner, statusOf(TECH, id), "final status of job " + id);
        }
        assertEquals(jobCount, granted);
        assertEquals(jobCount, rejected);

        // NFR-3 invariant: nothing was released or consumed by any status change.
        assertEquals(stockBefore, stock(), "stock after the race");
        assertEquals(SEED[1] - jobCount, stock().get(2), "part 2 after the race");
        assertEquals(SEED[0], stock().get(1));
        assertEquals(SEED[2], stock().get(3));
        assertEquals(SEED[3], stock().get(4));
        assertEquals(SEED[4], stock().get(5));
        for (long id : ids) {
            assertEquals(Map.of(2, 1), reservations(id), "reservations of job " + id);
        }
    }

    // ---------------------------------------------------------------- AC: conflicts and not found

    @Test
    void F3_AC_3_completedJobCannotBeCancelled() throws Exception {
        assertClosedJobRejects(JobStatus.COMPLETED, "CANCELLED");
    }

    @Test
    void F3_AC_4_cancelledJobCannotBeCompleted() throws Exception {
        assertClosedJobRejects(JobStatus.CANCELLED, "COMPLETED");
    }

    @Test
    void F3_AC_5_completedJobCannotBeCompletedAgain() throws Exception {
        assertClosedJobRejects(JobStatus.COMPLETED, "COMPLETED");
    }

    @Test
    void F3_AC_18_cancelledJobCannotBeCancelledAgain() throws Exception {
        assertClosedJobRejects(JobStatus.CANCELLED, "CANCELLED");
    }

    @Test
    void F3_AC_6_unknownJobIsNotFoundAndNoJobIsAdded() throws Exception {
        int jobsBefore = totalJobs();
        MvcResult r = patchStatus(9999, "COMPLETED");
        String message = assertApiError(r, 404);
        assertTrue(message.contains("9999"), "message should name job 9999: " + message);
        assertEquals(jobsBefore, totalJobs(), "number of jobs");
    }

    @Test
    void F3_AC_17_secondIdenticalRequestIsRejectedAndNamesTheNewStatus() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        assertEquals(200, code(patchStatus(id, "COMPLETED")));
        MvcResult second = patchStatus(id, "COMPLETED");
        assertConflictNaming(second, id, "COMPLETED");
        assertEquals("COMPLETED", statusOf(TECH, id));
    }

    // ---------------------------------------------------------------- AC: reservations

    @Test
    void F3_AC_11_reservationsAndStockSurviveCancelAndComplete() throws Exception {
        assertReservationsKeptAcrossChange();
    }

    @Test
    void F3_AC_13_reservationAfterCompletionIsRejected() throws Exception {
        assertReservationAfterChangeRejected("COMPLETED");
    }

    @Test
    void F3_AC_27_reservationAfterCancellationIsRejected() throws Exception {
        assertReservationAfterChangeRejected("CANCELLED");
    }

    // ---------------------------------------------------------------- AC: other jobs, concurrency, booking

    @Test
    void F3_AC_15_otherJobOfTheSameTechnicianIsUnchanged() throws Exception {
        long j1 = newJob(TECH, DAY, DAY.plusHours(1), JobStatus.SCHEDULED);
        long j2 = newJob(TECH, DAY.plusDays(1), DAY.plusDays(1).plusHours(1), JobStatus.SCHEDULED);
        JsonNode j2Before = jobFromListing(TECH, j2);
        int jobsBefore = totalJobs();

        assertEquals(200, code(patchStatus(j1, "COMPLETED")));

        assertEquals(j2Before, jobFromListing(TECH, j2), "J2 must be unchanged");
        assertEquals("SCHEDULED", statusOf(TECH, j2));
        assertEquals(jobsBefore, totalJobs(), "number of jobs");
    }

    @Test
    void F3_AC_14_twentyJobsEachGetExactlyOneOkAndOneConflict() throws Exception {
        runRaceAndAssert(20);
    }

    @Test
    void F3_AC_31_cancelledJobStillBlocksItsSlotForBookings() throws Exception {
        LocalDateTime start = LocalDateTime.of(2032, 5, 5, 10, 0);
        LocalDateTime end = start.plusHours(1);
        long id = newJob(TECH, start, end, JobStatus.SCHEDULED);
        assertEquals(200, code(patchStatus(id, "CANCELLED")));
        int jobsBefore = totalJobs();

        MvcResult r = bookOverlapping(start, end);

        assertApiError(r, 409);
        assertEquals(jobsBefore, totalJobs(), "no job was added");
    }

    private MvcResult bookOverlapping(LocalDateTime start, LocalDateTime end) throws Exception {
        String json = "{\"technicianId\": " + TECH + ", \"customerName\": \"F3 booking\", "
                + "\"startTime\": \"" + start + "\", \"endTime\": \"" + end + "\"}";
        return mockMvc.perform(post("/api/jobs").contentType(MediaType.APPLICATION_JSON).content(json))
                .andReturn();
    }

    // ---------------------------------------------------------------- EC

    @Test
    void F3_EC_7_closedJobWithAnyAllowedTargetIsConflict() throws Exception {
        assertClosedJobRejects(JobStatus.COMPLETED, "COMPLETED");
        assertClosedJobRejects(JobStatus.COMPLETED, "CANCELLED");
        assertClosedJobRejects(JobStatus.CANCELLED, "COMPLETED");
        assertClosedJobRejects(JobStatus.CANCELLED, "CANCELLED");
    }

    @Test
    void F3_EC_8_sameValidRequestTwiceGivesOkThenConflict() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        assertEquals(200, code(patchStatus(id, "CANCELLED")));
        assertConflictNaming(patchStatus(id, "CANCELLED"), id, "CANCELLED");
        assertEquals("CANCELLED", statusOf(TECH, id));
    }

    @Test
    void F3_EC_9_twoRequestsForOneJobAtTheSameMomentGiveOneOkAndOneConflict() throws Exception {
        runRaceAndAssert(5);
    }

    @Test
    void F3_EC_11_cancelledJobKeepsItsReservationsAndStock() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        assertEquals(201, code(reserve(id, 3, 2)));
        Map<Integer, Integer> stockBefore = stock();

        assertEquals(200, code(patchStatus(id, "CANCELLED")));

        assertEquals("CANCELLED", statusOf(TECH, id));
        assertEquals(Map.of(3, 2), reservations(id));
        assertEquals(stockBefore, stock());
        assertEquals(4, stock().get(3), "part 3 stays reserved (known gap G-1)");
    }

    @Test
    void F3_EC_13_completedJobStillBlocksItsSlotForBookings() throws Exception {
        LocalDateTime start = LocalDateTime.of(2032, 5, 6, 10, 0);
        LocalDateTime end = start.plusHours(1);
        long id = newJob(TECH, start, end, JobStatus.SCHEDULED);
        assertEquals(200, code(patchStatus(id, "COMPLETED")));

        MvcResult r = bookOverlapping(start.plusMinutes(30), end.plusMinutes(30));

        assertApiError(r, 409);
    }

    // ---------------------------------------------------------------- NFR-3

    @Test
    void F3_NFR_3_availablePlusReservedEqualsSeededAfterTheRace() throws Exception {
        runRaceAndAssert(20);
    }

    // ---------------------------------------------------------------- ADR-016 Confirmation

    @Test
    void ADR016_AC_14_twentyJobsRaceWithNfr3InvariantAfterTheRun() throws Exception {
        runRaceAndAssert(20);
    }

    @Test
    void ADR016_AC_13_AC_27_reservationAfterTheChangeIsRejectedAndNothingMoves() throws Exception {
        assertReservationAfterChangeRejected("COMPLETED");
        assertReservationAfterChangeRejected("CANCELLED");
    }

    @Test
    void ADR016_AC_11_reservationMadeBeforeTheChangeIsKept() throws Exception {
        assertReservationsKeptAcrossChange();
    }

    @Test
    void ADR016_AC_3_AC_4_AC_5_AC_6_AC_17_AC_18_rejectionsChangeNothing() throws Exception {
        assertRejectionsChangeNothing();
    }
}
