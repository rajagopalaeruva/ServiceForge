package com.serviceforge.controller;

import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import com.serviceforge.testsupport.Feature4Clock;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.test.web.servlet.MvcResult;
import tools.jackson.databind.JsonNode;

import java.time.DayOfWeek;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.Callable;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * T-t3 (HTTP part): slaState on read, closedAt on close, listing, status-change response, mock
 * data, concurrency. Written from spec 1.1, ADR-025 and ADR-026. MockMvc, no port, one @Primary clock.
 * Booked jobs use technician 3 on unique future days; the clock is set per step.
 */
@SpringBootTest(properties = "serviceforge.test.suite=f4-t3-http")
@AutoConfigureMockMvc
@Import(Feature4Clock.Config.class)
class Feature4SlaStateHttpTest extends Feature4HttpSupport {

    @BeforeEach
    void resetClock() {
        clock().set(T0);
        clock().setTick(0);
    }

    private static final LocalDateTime D18 = LocalDateTime.of(2026, 12, 18, 0, 0);

    private static LocalDateTime at(int day, int hour, int minute) {
        return LocalDateTime.of(2026, 12, day, hour, minute, 0);
    }

    private String stateOf(long id) throws Exception {
        return jobFromListing(TECH, id).path("slaState").asString();
    }

    /** A P1 job created 2026-12-18 10:00 (due 14:00). */
    private long p1At10() throws Exception {
        return bookOk("P1", at(18, 10, 0));
    }

    private MvcResult patchAt(LocalDateTime now, long id, String target) throws Exception {
        clock().set(now);
        return patchStatus(id, target);
    }

    // ------------------------------------------------------------ state rules over HTTP

    @Test
    void F4_AC_13_CompletedInTimeIsMetWhateverNowIsLater() throws Exception {
        long a = p1At10();
        assertEquals(200, code(patchAt(at(18, 13, 0), a, "COMPLETED")));
        long b = p1At10();
        assertEquals(200, code(patchAt(at(18, 14, 0), b, "COMPLETED")));
        for (LocalDateTime later : new LocalDateTime[]{at(18, 15, 0), at(25, 9, 0)}) {
            clock().set(later);
            assertEquals("MET", stateOf(a));
            assertEquals("MET", stateOf(b));
        }
    }

    @Test
    void F4_AC_14_CompletedLateIsBreachedWhateverNowIsLater() throws Exception {
        long id = p1At10();
        assertEquals(200, code(patchAt(at(18, 14, 1), id, "COMPLETED")));
        for (LocalDateTime later : new LocalDateTime[]{at(18, 14, 2), at(25, 9, 0)}) {
            clock().set(later);
            assertEquals("BREACHED", stateOf(id));
        }
    }

    @Test
    void F4_AC_15_CancelledIsNotApplicableBeforeAndAfterDue() throws Exception {
        long id = p1At10();
        assertEquals(200, code(patchAt(at(18, 11, 0), id, "CANCELLED")));
        clock().set(at(18, 11, 30));
        assertEquals("NOT_APPLICABLE", stateOf(id));
        clock().set(at(19, 11, 30));
        assertEquals("NOT_APPLICABLE", stateOf(id));
    }

    @Test
    void F4_EC_9_ScheduledAfterDueIsBreachedAndCompletedAfterDueFollowsClosedAt() throws Exception {
        long open = p1At10();
        long inTime = p1At10();
        long late = p1At10();
        patchAt(at(18, 12, 0), inTime, "COMPLETED");
        patchAt(at(18, 15, 0), late, "COMPLETED");
        clock().set(at(22, 9, 0));
        assertEquals("BREACHED", stateOf(open));
        assertEquals("MET", stateOf(inTime));
        assertEquals("BREACHED", stateOf(late));
    }

    @Test
    void F4_AC_16_TwoReadsAtTwoClockValuesGiveDifferentStatesAndWriteNothing() throws Exception {
        long id = p1At10();
        Job stored = dataStore.findJob(id).orElseThrow();
        Object[] before = snapshot(stored);
        clock().set(at(18, 11, 0));
        String first = stateOf(id);
        clock().set(at(18, 12, 30));
        String second = stateOf(id);
        clock().set(at(18, 14, 1));
        String third = stateOf(id);
        assertEquals("ON_TRACK", first);
        assertEquals("AT_RISK", second);
        assertEquals("BREACHED", third);
        assertArrayEqualsSnapshot(before, snapshot(dataStore.findJob(id).orElseThrow()));
    }

    @Test
    void F4_NFR_4_ReadingTheListingWritesNoJobData() throws Exception {
        p1At10();
        bookOk("P2", at(18, 18, 0));
        bookOk("P3", at(19, 12, 0));
        List<Object[]> before = new ArrayList<>();
        for (Job j : dataStore.getAllJobs()) {
            before.add(snapshot(j));
        }
        for (LocalDateTime now : new LocalDateTime[]{at(18, 11, 0), at(20, 5, 31), at(30, 9, 0)}) {
            clock().set(now);
            for (long t = 1; t <= 3; t++) {
                listing(t);
            }
        }
        List<Job> after = dataStore.getAllJobs();
        assertEquals(before.size(), after.size());
        for (int i = 0; i < before.size(); i++) {
            assertArrayEqualsSnapshot(before.get(i), snapshot(after.get(i)));
        }
    }

    @Test
    void F4_NFR_1_FixedClockGivesTheSameResponseOnEveryRead() throws Exception {
        long id = p1At10();
        clock().set(at(18, 12, 30));
        String a = jobFromListing(TECH, id).toString();
        String b = jobFromListing(TECH, id).toString();
        assertEquals(a, b);
        assertEquals("AT_RISK", jobFromListing(TECH, id).path("slaState").asString());
    }

    private static Object[] snapshot(Job j) {
        return new Object[]{j.getStatus(), j.getClosedAt(), j.getPriority(), j.getCreatedAt(), j.getSlaDueAt(),
                j.getStartTime(), j.getEndTime(), j.getCustomerName()};
    }

    private static void assertArrayEqualsSnapshot(Object[] expected, Object[] actual) {
        org.junit.jupiter.api.Assertions.assertArrayEquals(expected, actual, "stored job fields changed by a read");
    }

    // ------------------------------------------------------------ closedAt

    @Test
    void F4_AC_17_ClosedAtIsTheClockAtTheChangeForCompletedAndCancelled() throws Exception {
        long done = p1At10();
        long cancelled = p1At10();
        long open = p1At10();
        LocalDateTime t1 = at(18, 11, 7);
        LocalDateTime t2 = at(18, 11, 9);
        MvcResult r1 = patchAt(t1, done, "COMPLETED");
        MvcResult r2 = patchAt(t2, cancelled, "CANCELLED");
        assertEquals(t1, dt(body(r1).path("closedAt")));
        assertEquals(t2, dt(body(r2).path("closedAt")));
        clock().set(at(20, 9, 0));
        assertEquals(t1, dt(jobFromListing(TECH, done).path("closedAt")));
        assertEquals(t2, dt(jobFromListing(TECH, cancelled).path("closedAt")));
        assertTrue(jobFromListing(TECH, open).path("closedAt").isNull());
    }

    @Test
    void F4_AC_18_RejectedChangesLeaveClosedAtUnchanged() throws Exception {
        long id = p1At10();
        LocalDateTime t = at(18, 11, 0);
        assertEquals(200, code(patchAt(t, id, "COMPLETED")));
        // 409 on a closed job, with the clock later
        assertEquals(409, code(patchAt(at(18, 12, 0), id, "CANCELLED")));
        assertEquals(t, dt(jobFromListing(TECH, id).path("closedAt")));
        assertEquals("COMPLETED", statusOf(TECH, id));
        // 404 for an unknown job
        clock().set(at(18, 12, 5));
        assertEquals(404, code(patchStatus(987654, "COMPLETED")));
        assertEquals(t, dt(jobFromListing(TECH, id).path("closedAt")));
        // 400 on an open job and on the closed job
        long open = p1At10();
        clock().set(at(18, 12, 6));
        assertEquals(400, code(patchRaw(String.valueOf(open), "{\"status\":\"NOPE\"}")));
        assertEquals(400, code(patchRaw(String.valueOf(id), "{\"status\":\"NOPE\"}")));
        assertEquals(400, code(patchRaw(String.valueOf(open), "{bad json")));
        assertTrue(jobFromListing(TECH, open).path("closedAt").isNull());
        assertEquals(t, dt(jobFromListing(TECH, id).path("closedAt")));
    }

    // ------------------------------------------------------------ listing and status response

    @Test
    void F4_AC_20_ListingGivesFiveFieldsWithTheRulesValues() throws Exception {
        long p1 = bookOk("P1", at(18, 10, 0));
        long p2 = bookOk("P2", at(17, 10, 0));
        long p3 = bookOk("P3", at(17, 10, 0));
        long closedP1 = bookOk("P1", at(18, 10, 0));
        long cancelledP3 = bookOk("P3", at(17, 10, 0));
        patchAt(at(18, 13, 0), closedP1, "COMPLETED");
        patchAt(at(18, 10, 30), cancelledP3, "CANCELLED");
        clock().set(at(18, 12, 30));
        for (JsonNode j : listing(TECH)) {
            assertFiveFields(j);
        }
        JsonNode j1 = jobFromListing(TECH, p1);
        assertEquals("P1", j1.path("priority").asString());
        assertEquals(at(18, 10, 0), dt(j1.path("createdAt")));
        assertEquals(at(18, 14, 0), dt(j1.path("slaDueAt")));
        assertEquals("AT_RISK", j1.path("slaState").asString());
        assertTrue(j1.path("closedAt").isNull());
        JsonNode j2 = jobFromListing(TECH, p2);
        assertEquals("P2", j2.path("priority").asString());
        assertEquals(at(18, 10, 0), dt(j2.path("slaDueAt")));
        assertEquals("BREACHED", j2.path("slaState").asString());
        JsonNode j3 = jobFromListing(TECH, p3);
        assertEquals(at(22, 10, 0), dt(j3.path("slaDueAt")));
        assertEquals("ON_TRACK", j3.path("slaState").asString());
        JsonNode c = jobFromListing(TECH, closedP1);
        assertEquals("MET", c.path("slaState").asString());
        assertEquals(at(18, 13, 0), dt(c.path("closedAt")));
        JsonNode x = jobFromListing(TECH, cancelledP3);
        assertEquals("NOT_APPLICABLE", x.path("slaState").asString());
        assertEquals(at(18, 10, 30), dt(x.path("closedAt")));
        assertSixFieldsKept(x);
    }

    @Test
    void F4_AC_21_StatusChangeResponseHasFiveFieldsWithClosedAtSet() throws Exception {
        long id = p1At10();
        LocalDateTime t = at(18, 13, 30);
        MvcResult r = patchAt(t, id, "COMPLETED");
        assertEquals(200, code(r));
        JsonNode j = body(r);
        assertSixFieldsKept(j);
        assertFiveFields(j);
        assertEquals("COMPLETED", j.path("status").asString());
        assertEquals("P1", j.path("priority").asString());
        assertEquals(at(18, 10, 0), dt(j.path("createdAt")));
        assertEquals(at(18, 14, 0), dt(j.path("slaDueAt")));
        assertEquals(t, dt(j.path("closedAt")));
        assertEquals("MET", j.path("slaState").asString());
    }

    // ------------------------------------------------------------ mock data

    @Test
    void F4_AC_22_MockJobsHaveP3CreatedAtOneDayBeforeStartAndDueAndStateAtAFixedClock() throws Exception {
        int seen = 0;
        for (long tech = 1; tech <= 2; tech++) {
            MvcResult r = mockMvc.perform(
                    org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get("/api/technicians/" + tech + "/jobs"))
                    .andReturn();
            assertEquals(200, code(r));
            for (JsonNode j : body(r)) {
                seen++;
                assertFiveFields(j);
                assertEquals("P3", j.path("priority").asString());
                LocalDateTime start = dt(j.path("startTime"));
                LocalDateTime created = dt(j.path("createdAt"));
                assertEquals(start.minusDays(1), created);
                assertEquals("SCHEDULED", j.path("status").asString());
                assertTrue(j.path("closedAt").isNull());
                LocalDateTime due = dt(j.path("slaDueAt"));
                assertEquals(expectedP3Due(created), due);
                clock().set(created);
                assertEquals("ON_TRACK", jobFromListing(tech, j.path("id").asLong()).path("slaState").asString());
                clock().set(due);
                assertEquals("AT_RISK", jobFromListing(tech, j.path("id").asLong()).path("slaState").asString());
                clock().set(due.plusSeconds(1));
                assertEquals("BREACHED", jobFromListing(tech, j.path("id").asLong()).path("slaState").asString());
            }
        }
        assertTrue(seen >= 3, "three mock jobs expected, saw " + seen);
    }

    @Test
    void F4_AC_22_ClosedJobBuiltWithTheOldConstructorGetsClosedAtEqualToEndTime() throws Exception {
        LocalDateTime start = LocalDateTime.of(2033, 5, 10, 9, 0);
        LocalDateTime end = LocalDateTime.of(2033, 5, 10, 11, 0);
        long done = newJob(TECH, start, end, JobStatus.COMPLETED);
        long cancelled = newJob(TECH, start.plusDays(1), end.plusDays(1), JobStatus.CANCELLED);
        JsonNode d = jobFromListing(TECH, done);
        assertEquals("P3", d.path("priority").asString());
        assertEquals(start.minusDays(1), dt(d.path("createdAt")));
        assertEquals(end, dt(d.path("closedAt")));
        assertEquals(end.plusDays(1), dt(jobFromListing(TECH, cancelled).path("closedAt")));
        assertEquals("NOT_APPLICABLE", jobFromListing(TECH, cancelled).path("slaState").asString());
    }

    /** Independent P3 rule: 3 business days at the same time; a weekend start counts from Monday 09:00. */
    private static LocalDateTime expectedP3Due(LocalDateTime created) {
        LocalDateTime from = created;
        if (created.getDayOfWeek() == DayOfWeek.SATURDAY) {
            from = created.toLocalDate().plusDays(2).atTime(9, 0);
        } else if (created.getDayOfWeek() == DayOfWeek.SUNDAY) {
            from = created.toLocalDate().plusDays(1).atTime(9, 0);
        }
        int left = 3;
        LocalDateTime d = from;
        while (left > 0) {
            d = d.plusDays(1);
            if (d.getDayOfWeek() != DayOfWeek.SATURDAY && d.getDayOfWeek() != DayOfWeek.SUNDAY) {
                left--;
            }
        }
        return d;
    }

    // ------------------------------------------------------------ concurrency

    private void raceTwoChanges(String targetA, String targetB, LocalDateTime t) throws Exception {
        long id = p1At10();
        clock().set(t);
        List<Callable<MvcResult>> tasks = new ArrayList<>();
        tasks.add(() -> patchStatus(id, targetA));
        tasks.add(() -> patchStatus(id, targetB));
        List<MvcResult> results = raceAll(tasks);
        int ok = 0;
        int conflict = 0;
        String winner = null;
        for (int i = 0; i < 2; i++) {
            int c = code(results.get(i));
            if (c == 200) {
                ok++;
                winner = i == 0 ? targetA : targetB;
            } else if (c == 409) {
                conflict++;
            }
        }
        assertEquals(1, ok, "exactly one 200");
        assertEquals(1, conflict, "exactly one 409");
        JsonNode stored = jobFromListing(TECH, id);
        assertEquals(winner, stored.path("status").asString());
        assertEquals(t, dt(stored.path("closedAt")));
    }

    @Test
    void F4_AC_32_TwoSimultaneousChangesOneWinsAndClosedAtIsT() throws Exception {
        for (int i = 0; i < 10; i++) {
            raceTwoChanges("COMPLETED", "CANCELLED", at(18, 11, i));
        }
    }

    @Test
    void F4_EC_10_TwoConcurrentIdenticalChangesOneWinnerClosedAtIsTheWinnersClockTime() throws Exception {
        for (int i = 0; i < 10; i++) {
            raceTwoChanges("COMPLETED", "COMPLETED", at(18, 12, i));
        }
    }
}
