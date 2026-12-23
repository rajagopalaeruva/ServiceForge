package com.serviceforge.service;

import com.serviceforge.data.MockDataStore;
import com.serviceforge.exception.ConflictException;
import com.serviceforge.exception.NotFoundException;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import com.serviceforge.model.JobView;
import com.serviceforge.model.Priority;
import com.serviceforge.model.SlaState;
import com.serviceforge.testsupport.Feature4Clock;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * T-t3 (service part): ADR-026 ticking-clock test and ADR-025 DR-2 tests. No Spring context.
 * Written from the ADR Confirmation sections, using only public constructors and methods.
 */
class Feature4ClosedAtServiceTest {

    private static final LocalDateTime T = LocalDateTime.of(2026, 12, 18, 10, 0, 0);

    private MockDataStore store;
    private Feature4Clock clock;
    private PartsReservationService service;

    @BeforeEach
    void setUp() {
        store = new MockDataStore();
        store.seed();
        clock = new Feature4Clock();
        clock.set(T);
        service = new PartsReservationService(store, clock);
    }

    private Job scheduledJob(long tech) {
        Job job = new Job(store.nextJobId(), tech, "F4 service", T.plusDays(30), T.plusDays(30).plusHours(1),
                JobStatus.SCHEDULED, Priority.P1, T, T.plusHours(4), null);
        store.save(job);
        return job;
    }

    @Test
    void F4_NFR_1_SuccessfulChangeReadsTheClockOnceAndClosedAtIsThatValue() {
        Job job = scheduledJob(3);
        clock.setTick(1);
        clock.resetReads();
        service.changeJobStatus(job.getId(), JobStatus.COMPLETED);
        assertEquals(1, clock.reads(), "one clock read on a successful change");
        assertEquals(T, job.getClosedAt(), "closedAt is the single value read");
        assertEquals(JobStatus.COMPLETED, job.getStatus());
    }

    @Test
    void F4_AC_18_RejectedChangesReadTheClockZeroTimesAndLeaveClosedAt() {
        Job job = scheduledJob(3);
        service.changeJobStatus(job.getId(), JobStatus.CANCELLED);
        LocalDateTime closed = job.getClosedAt();
        assertEquals(T, closed);
        clock.setTick(1);
        clock.resetReads();
        assertThrows(ConflictException.class, () -> service.changeJobStatus(job.getId(), JobStatus.COMPLETED));
        assertThrows(NotFoundException.class, () -> service.changeJobStatus(987654L, JobStatus.COMPLETED));
        assertEquals(0, clock.reads(), "a rejected change does not read the clock");
        assertEquals(closed, job.getClosedAt());
        assertEquals(JobStatus.CANCELLED, job.getStatus());
    }

    @Test
    void F4_AC_17_StoredScheduledJobWithAClosedAtMapsToNullClosedAtAndAnOpenState() {
        Job job = scheduledJob(3);
        job.setClosedAt(T.plusHours(1));
        clock.set(T.plusHours(1));
        JobView view = new SlaJobMapper(clock).toView(job);
        assertNull(view.getClosedAt());
        assertEquals(JobStatus.SCHEDULED, view.getStatus());
        assertTrue(view.getSlaState() == SlaState.ON_TRACK || view.getSlaState() == SlaState.AT_RISK
                || view.getSlaState() == SlaState.BREACHED, "state " + view.getSlaState());
        assertEquals(SlaState.ON_TRACK, view.getSlaState());
    }

    @Test
    void F4_AC_17_ClosedStatusWithNullClosedAtUsesEndTimeAndDoesNotThrow() {
        Job job = scheduledJob(3);
        job.setStatus(JobStatus.COMPLETED);
        JobView view = new SlaJobMapper(clock).toView(job);
        assertEquals(job.getEndTime(), view.getClosedAt());
        assertEquals(JobStatus.COMPLETED, view.getStatus());
    }

    @Test
    void F4_AC_17_ViewCarriesTheStoredFieldsAndDoesNotChangeTheStoredJob() {
        Job job = scheduledJob(3);
        JobView view = new SlaJobMapper(clock).toView(job);
        assertEquals(job.getId(), view.getId());
        assertEquals(job.getPriority(), view.getPriority());
        assertEquals(job.getCreatedAt(), view.getCreatedAt());
        assertEquals(job.getSlaDueAt(), view.getSlaDueAt());
        assertNull(job.getClosedAt());
        assertEquals(JobStatus.SCHEDULED, job.getStatus());
    }

    @Test
    void F4_EC_10_ReadersAgainstAStatusChangeLoopNeverSeeAMixedView() throws Exception {
        int n = 400;
        List<Job> jobs = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            jobs.add(scheduledJob(3));
        }
        SlaJobMapper mapper = new SlaJobMapper(clock);
        AtomicBoolean done = new AtomicBoolean(false);
        AtomicReference<String> problem = new AtomicReference<>();
        ExecutorService pool = Executors.newFixedThreadPool(4);
        try {
            List<Future<?>> readers = new ArrayList<>();
            for (int r = 0; r < 3; r++) {
                readers.add(pool.submit(() -> {
                    while (!done.get()) {
                        for (Job j : jobs) {
                            JobView v = mapper.toView(j);
                            if (v.getStatus() == JobStatus.SCHEDULED && v.getClosedAt() != null) {
                                problem.compareAndSet(null, "SCHEDULED with closedAt " + v.getClosedAt());
                            }
                            if (v.getStatus() != JobStatus.SCHEDULED && v.getClosedAt() == null) {
                                problem.compareAndSet(null, "closed " + v.getStatus() + " with null closedAt");
                            }
                        }
                    }
                }));
            }
            Future<?> writer = pool.submit(() -> {
                for (int i = 0; i < n; i++) {
                    service.changeJobStatus(jobs.get(i).getId(), i % 2 == 0 ? JobStatus.COMPLETED : JobStatus.CANCELLED);
                }
                done.set(true);
            });
            writer.get(60, TimeUnit.SECONDS);
            for (Future<?> f : readers) {
                f.get(30, TimeUnit.SECONDS);
            }
        } finally {
            done.set(true);
            pool.shutdownNow();
        }
        assertNull(problem.get(), "mixed view seen");
        for (Job j : jobs) {
            assertNotNull(j.getClosedAt());
        }
    }
}
