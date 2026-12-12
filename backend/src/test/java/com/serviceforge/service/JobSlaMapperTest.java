package com.serviceforge.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.util.List;

import org.junit.jupiter.api.Test;

import com.serviceforge.dto.JobSlaResponse;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;

/** Developer's unit tests for JobSlaMapper. Each test builds its own Clock relative to the job's startTime. */
class JobSlaMapperTest {

    private static final ZoneId ZONE = ZoneId.of("UTC");

    private static Clock at(LocalDateTime time) {
        return Clock.fixed(time.atZone(ZONE).toInstant(), ZONE);
    }

    private static Job job(LocalDateTime start, LocalDateTime end, JobStatus status) {
        return new Job(7L, 3L, "Acme", start, end, status);
    }

    private static JobSlaResponse map(Job job, LocalDateTime now) {
        return new JobSlaMapper(at(now)).toResponse(job);
    }

    @Test
    void F4U_AC_1_deadlineIsStartPlusFourHours() {
        LocalDateTime start = LocalDateTime.of(2031, 3, 4, 9, 0);
        JobSlaResponse r = map(job(start, start.plusHours(1), JobStatus.SCHEDULED), start);
        assertEquals(LocalDateTime.of(2031, 3, 4, 13, 0), r.getSlaDeadline());
    }

    @Test
    void F4U_AC_2_oneSecondBeforeDeadlineIsNotBreached() {
        LocalDateTime start = LocalDateTime.of(2031, 3, 5, 9, 0);
        Job j = job(start, start.plusHours(1), JobStatus.SCHEDULED);
        assertFalse(map(j, start.plusHours(4).minusSeconds(1)).isSlaBreached());
    }

    @Test
    void F4U_AC_3_exactlyAtDeadlineIsNotBreached() {
        LocalDateTime start = LocalDateTime.of(2031, 3, 6, 9, 0);
        Job j = job(start, start.plusHours(1), JobStatus.SCHEDULED);
        assertFalse(map(j, start.plusHours(4)).isSlaBreached());
    }

    @Test
    void F4U_AC_4_oneSecondAfterDeadlineIsBreached() {
        LocalDateTime start = LocalDateTime.of(2031, 3, 7, 9, 0);
        Job j = job(start, start.plusHours(1), JobStatus.SCHEDULED);
        assertTrue(map(j, start.plusHours(4).plusSeconds(1)).isSlaBreached());
    }

    @Test
    void F4U_AC_5_completedIsNeverBreached() {
        LocalDateTime start = LocalDateTime.of(2031, 3, 8, 9, 0);
        Job j = job(start, start.plusHours(1), JobStatus.COMPLETED);
        assertFalse(map(j, start.plusDays(30)).isSlaBreached());
    }

    @Test
    void F4U_AC_6_cancelledIsNeverBreached() {
        LocalDateTime start = LocalDateTime.of(2031, 3, 9, 9, 0);
        Job j = job(start, start.plusHours(1), JobStatus.CANCELLED);
        assertFalse(map(j, start.plusDays(30)).isSlaBreached());
    }

    @Test
    void F4U_FR_7_copiesTheSixJobFieldsAndStatus() {
        LocalDateTime start = LocalDateTime.of(2031, 3, 10, 9, 0);
        LocalDateTime end = start.plusHours(2);
        JobSlaResponse r = map(job(start, end, JobStatus.CANCELLED), start);
        assertEquals(7L, r.getId());
        assertEquals(3L, r.getTechnicianId());
        assertEquals("Acme", r.getCustomerName());
        assertEquals(start, r.getStartTime());
        assertEquals(end, r.getEndTime());
        assertEquals(JobStatus.CANCELLED, r.getStatus());
    }

    @Test
    void F4U_NFR_1_mappingDoesNotChangeTheStoredJob() {
        LocalDateTime start = LocalDateTime.of(2031, 3, 11, 9, 0);
        Job j = job(start, start.plusHours(1), JobStatus.SCHEDULED);
        map(j, start.plusDays(1));
        assertEquals(JobStatus.SCHEDULED, j.getStatus());
        assertEquals(start, j.getStartTime());
    }

    @Test
    void F4U_FR_6_aListIsMappedWithOneNow() {
        LocalDateTime start = LocalDateTime.of(2031, 3, 12, 9, 0);
        Job a = job(start, start.plusHours(1), JobStatus.SCHEDULED);
        Job b = job(start, start.plusHours(1), JobStatus.SCHEDULED);
        List<Job> out = new JobSlaMapper(at(start.plusHours(4).plusSeconds(1))).toResponses(List.of(a, b));
        assertEquals(2, out.size());
        assertTrue(((JobSlaResponse) out.get(0)).isSlaBreached());
        assertTrue(((JobSlaResponse) out.get(1)).isSlaBreached());
    }

    @Test
    void F4U_FR_6_aSteppingClockIsReadOncePerList() {
        LocalDateTime start = LocalDateTime.of(2031, 3, 13, 9, 0);
        Instant first = start.plusHours(4).atZone(ZONE).toInstant();
        int[] reads = {0};
        Clock stepping = new Clock() {
            @Override public ZoneId getZone() { return ZONE; }
            @Override public Clock withZone(ZoneId zone) { return this; }
            @Override public Instant instant() { return first.plusSeconds(reads[0]++); }
        };
        Job a = job(start, start.plusHours(1), JobStatus.SCHEDULED);
        Job b = job(start, start.plusHours(1), JobStatus.SCHEDULED);
        new JobSlaMapper(stepping).toResponses(List.of(a, b));
        assertEquals(1, reads[0]);
    }

    @Test
    void F4U_EC_7_deadlineCrossesMidnightAndYearEnd() {
        LocalDateTime start = LocalDateTime.of(2031, 12, 31, 22, 0);
        JobSlaResponse r = map(job(start, start.plusHours(1), JobStatus.SCHEDULED), start);
        assertEquals(LocalDateTime.of(2032, 1, 1, 2, 0), r.getSlaDeadline());
    }

    @Test
    void F4U_EC_8_jobLongerThanFourHoursUsesStartNotEnd() {
        LocalDateTime start = LocalDateTime.of(2031, 3, 14, 8, 0);
        Job j = job(start, start.plusHours(9), JobStatus.SCHEDULED);
        assertEquals(start.plusHours(4), map(j, start).getSlaDeadline());
        assertTrue(map(j, start.plusHours(4).plusSeconds(1)).isSlaBreached());
    }

    @Test
    void F4U_FR_4_statusIsReadOnce() {
        LocalDateTime start = LocalDateTime.of(2031, 3, 15, 9, 0);
        int[] calls = {0};
        Job flipping = new Job(1L, 1L, "X", start, start.plusHours(1), JobStatus.SCHEDULED) {
            @Override public JobStatus getStatus() {
                return calls[0]++ == 0 ? JobStatus.SCHEDULED : JobStatus.COMPLETED;
            }
        };
        JobSlaResponse r = map(flipping, start.plusDays(1));
        assertEquals(1, calls[0]);
        assertEquals(JobStatus.SCHEDULED, r.getStatus());
        assertTrue(r.isSlaBreached());
    }
}