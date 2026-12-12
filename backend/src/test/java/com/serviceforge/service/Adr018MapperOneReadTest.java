package com.serviceforge.service;

import com.serviceforge.dto.JobSlaResponse;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import org.junit.jupiter.api.Test;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.ZoneOffset;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * T-v3 (ADR-018 DR-1, Confirmation): the mapper reads {@code Job.status} once per job and the current
 * time once per call. Plain unit tests with a recording {@code Job} subclass and a counting clock.
 * Not a claim about a true concurrent status change (spec G-1, EC-12): that stays untested.
 */
class Adr018MapperOneReadTest {

    private static final ZoneId ZONE = ZoneOffset.UTC;

    /** A Job whose getStatus() returns the first value once, then the second value, and counts reads. */
    private static final class RecordingJob extends Job {
        private final JobStatus first;
        private final JobStatus later;
        private final AtomicInteger reads = new AtomicInteger();

        RecordingJob(long id, LocalDateTime start, JobStatus first, JobStatus later) {
            super(id, 1L, "Recording", start, start.plusHours(1), first);
            this.first = first;
            this.later = later;
        }

        @Override
        public JobStatus getStatus() {
            return reads.getAndIncrement() == 0 ? first : later;
        }

        int reads() {
            return reads.get();
        }
    }

    /** A clock that returns base + n seconds on its n-th instant() call and counts the calls. */
    private static final class AdvancingClock extends Clock {
        private final Instant base;
        private final AtomicInteger calls = new AtomicInteger();

        AdvancingClock(LocalDateTime base) {
            this.base = base.toInstant(ZoneOffset.UTC);
        }

        @Override
        public ZoneId getZone() {
            return ZONE;
        }

        @Override
        public Clock withZone(ZoneId zone) {
            return this;
        }

        @Override
        public Instant instant() {
            return base.plusSeconds(calls.incrementAndGet());
        }

        int calls() {
            return calls.get();
        }
    }

    private static Clock fixedAt(LocalDateTime local) {
        return Clock.fixed(local.toInstant(ZoneOffset.UTC), ZONE);
    }

    @Test
    void ADR018_DR1_statusAndBreachedAgreeOnTheSameSingleRead_scheduledThenCompleted() {
        LocalDateTime start = LocalDateTime.of(2210, 3, 1, 9, 0);
        JobSlaMapper mapper = new JobSlaMapper(fixedAt(start.plusHours(4).plusSeconds(1)));
        RecordingJob job = new RecordingJob(1L, start, JobStatus.SCHEDULED, JobStatus.COMPLETED);

        JobSlaResponse r = mapper.toResponse(job);

        assertEquals(JobStatus.SCHEDULED, r.getStatus(), "status is the value of the one read");
        assertTrue(r.isSlaBreached(), "breached follows the same SCHEDULED value, past the deadline");
    }

    @Test
    void ADR018_DR1_statusAndBreachedAgreeOnTheSameSingleRead_completedThenScheduled() {
        LocalDateTime start = LocalDateTime.of(2211, 3, 1, 9, 0);
        JobSlaMapper mapper = new JobSlaMapper(fixedAt(start.plusHours(4).plusSeconds(1)));
        RecordingJob job = new RecordingJob(2L, start, JobStatus.COMPLETED, JobStatus.SCHEDULED);

        JobSlaResponse r = mapper.toResponse(job);

        assertEquals(JobStatus.COMPLETED, r.getStatus(), "status is the value of the one read");
        assertFalse(r.isSlaBreached(), "a COMPLETED value read once means not breached, even past the deadline");
    }

    @Test
    void ADR018_DR1_mappingOneJobReadsStatusExactlyOnce() {
        LocalDateTime start = LocalDateTime.of(2212, 3, 1, 9, 0);
        JobSlaMapper mapper = new JobSlaMapper(fixedAt(start));
        RecordingJob job = new RecordingJob(3L, start, JobStatus.SCHEDULED, JobStatus.SCHEDULED);

        mapper.toResponse(job);

        assertEquals(1, job.reads(), "getStatus() calls during one mapping");
    }

    @Test
    void ADR018_DR1_mappingAListReadsStatusOncePerJobAndTheClockOnce() {
        LocalDateTime start = LocalDateTime.of(2213, 3, 1, 9, 0);
        // The n-th clock read returns base + n seconds. Base is D - 0 s, so the first read is D + 1 s.
        // To make a second read distinguishable, choose base so that read 1 equals D exactly:
        // not breached (deadline equal to now). Any second read would be D + 2 s: breached.
        LocalDateTime deadline = start.plusHours(4);
        AdvancingClock clock = new AdvancingClock(deadline.minusSeconds(1));
        JobSlaMapper mapper = new JobSlaMapper(clock);
        RecordingJob a = new RecordingJob(4L, start, JobStatus.SCHEDULED, JobStatus.SCHEDULED);
        RecordingJob b = new RecordingJob(5L, start, JobStatus.SCHEDULED, JobStatus.SCHEDULED);
        RecordingJob c = new RecordingJob(6L, start, JobStatus.SCHEDULED, JobStatus.SCHEDULED);

        List<Job> out = mapper.toResponses(List.of(a, b, c));

        assertEquals(1, clock.calls(), "the clock is read once for the whole list");
        assertEquals(1, a.reads());
        assertEquals(1, b.reads());
        assertEquals(1, c.reads());
        assertEquals(3, out.size());
        for (Job j : out) {
            assertFalse(((JobSlaResponse) j).isSlaBreached(),
                    "one now (equal to the deadline) is used for every job; equal is not breached");
        }
    }

    @Test
    void ADR018_DR1_mappingOneJobReadsTheClockOnce() {
        LocalDateTime start = LocalDateTime.of(2214, 3, 1, 9, 0);
        AdvancingClock clock = new AdvancingClock(start);
        JobSlaMapper mapper = new JobSlaMapper(clock);

        mapper.toResponse(new RecordingJob(7L, start, JobStatus.SCHEDULED, JobStatus.SCHEDULED));

        assertEquals(1, clock.calls(), "the clock is read once per single mapping");
    }
}
