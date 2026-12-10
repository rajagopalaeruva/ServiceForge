package com.serviceforge.service;

import com.serviceforge.data.MockDataStore;
import com.serviceforge.dto.ReservationLineRequest;
import com.serviceforge.dto.ReserveRequest;
import com.serviceforge.exception.ConflictException;
import com.serviceforge.exception.NotFoundException;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import com.serviceforge.model.Part;
import com.serviceforge.model.Reservation;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Developer's own unit tests for T-2 (Feature 3). Tagged F3U_, so they are not independent tests.
 * They build the store and service directly, with no Spring context.
 */
class PartsReservationServiceStatusChangeTest {

    private MockDataStore store;
    private PartsReservationService service;
    private Long jobId;

    @BeforeEach
    void setUp() {
        store = new MockDataStore();
        store.seed();
        service = new PartsReservationService(store);
        jobId = store.getAllJobs().get(0).getId();
    }

    private Job job(Long id) {
        return store.findJob(id).orElseThrow();
    }

    private static String describe(List<Part> stock) {
        StringBuilder sb = new StringBuilder();
        for (Part p : stock) {
            sb.append(p.getId()).append('=').append(p.getAvailable()).append(';');
        }
        return sb.toString();
    }

    private static String describeRes(List<Reservation> res) {
        StringBuilder sb = new StringBuilder();
        for (Reservation r : res) {
            sb.append(r.getPartId()).append('x').append(r.getQuantity()).append(';');
        }
        return sb.toString();
    }

    @Test
    void F3U_AC_1_successToCompletedChangesOnlyStatus() {
        Job before = job(jobId);
        Long tech = before.getTechnicianId();
        String customer = before.getCustomerName();
        Object start = before.getStartTime();
        Object end = before.getEndTime();

        Job result = service.changeJobStatus(jobId, JobStatus.COMPLETED);

        assertSame(job(jobId), result);
        assertEquals(JobStatus.COMPLETED, result.getStatus());
        assertEquals(jobId, result.getId());
        assertEquals(tech, result.getTechnicianId());
        assertEquals(customer, result.getCustomerName());
        assertEquals(start, result.getStartTime());
        assertEquals(end, result.getEndTime());
    }

    @Test
    void F3U_AC_2_successToCancelledChangesOnlyStatus() {
        Job before = job(jobId);
        Long tech = before.getTechnicianId();
        String customer = before.getCustomerName();

        Job result = service.changeJobStatus(jobId, JobStatus.CANCELLED);

        assertEquals(JobStatus.CANCELLED, result.getStatus());
        assertEquals(jobId, result.getId());
        assertEquals(tech, result.getTechnicianId());
        assertEquals(customer, result.getCustomerName());
    }

    @Test
    void F3U_AC_6_unknownJobGivesNotFoundNamingJobId() {
        NotFoundException e = assertThrows(NotFoundException.class,
                () -> service.changeJobStatus(9999L, JobStatus.COMPLETED));
        assertTrue(e.getMessage().contains("9999"), e.getMessage());
    }

    @Test
    void F3U_AC_3_completedJobGivesConflictNamingJobAndStatus() {
        service.changeJobStatus(jobId, JobStatus.COMPLETED);
        ConflictException e = assertThrows(ConflictException.class,
                () -> service.changeJobStatus(jobId, JobStatus.CANCELLED));
        assertTrue(e.getMessage().contains(String.valueOf(jobId)), e.getMessage());
        assertTrue(e.getMessage().contains("COMPLETED"), e.getMessage());
        assertEquals(JobStatus.COMPLETED, job(jobId).getStatus());
    }

    @Test
    void F3U_AC_4_cancelledJobGivesConflictNamingJobAndStatus() {
        service.changeJobStatus(jobId, JobStatus.CANCELLED);
        ConflictException e = assertThrows(ConflictException.class,
                () -> service.changeJobStatus(jobId, JobStatus.COMPLETED));
        assertTrue(e.getMessage().contains(String.valueOf(jobId)), e.getMessage());
        assertTrue(e.getMessage().contains("CANCELLED"), e.getMessage());
        assertEquals(JobStatus.CANCELLED, job(jobId).getStatus());
    }

    @Test
    void F3U_AC_5_sameTargetOnClosedJobStillConflicts() {
        service.changeJobStatus(jobId, JobStatus.COMPLETED);
        ConflictException e = assertThrows(ConflictException.class,
                () -> service.changeJobStatus(jobId, JobStatus.COMPLETED));
        assertTrue(e.getMessage().contains("COMPLETED"), e.getMessage());
        assertEquals(JobStatus.COMPLETED, job(jobId).getStatus());
    }

    @Test
    void F3U_rejectedCallChangesNothing() {
        service.changeJobStatus(jobId, JobStatus.CANCELLED);
        String stock = describe(service.listStock());
        String res = describeRes(service.getJobReservations(jobId));
        assertThrows(ConflictException.class, () -> service.changeJobStatus(jobId, JobStatus.COMPLETED));
        assertThrows(NotFoundException.class, () -> service.changeJobStatus(9999L, JobStatus.COMPLETED));
        assertEquals(JobStatus.CANCELLED, job(jobId).getStatus());
        assertEquals(stock, describe(service.listStock()));
        assertEquals(res, describeRes(service.getJobReservations(jobId)));
    }

    @Test
    void F3U_otherJobsAreUnchanged() {
        List<Job> all = store.getAllJobs();
        Long other = all.get(1).getId();
        JobStatus otherBefore = job(other).getStatus();
        service.changeJobStatus(jobId, JobStatus.COMPLETED);
        assertEquals(otherBefore, job(other).getStatus());
    }

    @Test
    void F3U_AC_11_successLeavesPartsAndReservationsUnchanged() {
        ReserveRequest req = new ReserveRequest();
        ReservationLineRequest line = new ReservationLineRequest();
        line.setPartId(2L);
        line.setQuantity(3);
        req.setLines(List.of(line));
        service.reserve(jobId, req);

        String stock = describe(service.listStock());
        String res = describeRes(service.getJobReservations(jobId));

        service.changeJobStatus(jobId, JobStatus.COMPLETED);

        assertEquals(stock, describe(service.listStock()));
        assertEquals(res, describeRes(service.getJobReservations(jobId)));
        assertEquals("2x3;", res);
    }

    @Test
    void F3U_closedJobRejectsLaterReservation() {
        service.changeJobStatus(jobId, JobStatus.CANCELLED);
        ReserveRequest req = new ReserveRequest();
        ReservationLineRequest line = new ReservationLineRequest();
        line.setPartId(2L);
        line.setQuantity(1);
        req.setLines(List.of(line));
        assertThrows(ConflictException.class, () -> service.reserve(jobId, req));
    }

    @Test
    void F3U_AC_14_twoThreadRaceGivesOneSuccessAndOneConflict() throws Exception {
        ExecutorService pool = Executors.newFixedThreadPool(2);
        try {
            for (int round = 0; round < 50; round++) {
                MockDataStore s = new MockDataStore();
                s.seed();
                PartsReservationService svc = new PartsReservationService(s);
                Long id = s.getAllJobs().get(0).getId();
                CountDownLatch ready = new CountDownLatch(2);
                CountDownLatch go = new CountDownLatch(1);
                List<Future<JobStatus>> futures = new ArrayList<>();
                for (JobStatus target : new JobStatus[] {JobStatus.COMPLETED, JobStatus.CANCELLED}) {
                    futures.add(pool.submit(() -> {
                        ready.countDown();
                        go.await();
                        try {
                            svc.changeJobStatus(id, target);
                            return target;
                        } catch (ConflictException e) {
                            return null;
                        }
                    }));
                }
                assertTrue(ready.await(5, TimeUnit.SECONDS));
                go.countDown();
                JobStatus winner = null;
                int wins = 0;
                int conflicts = 0;
                for (Future<JobStatus> f : futures) {
                    JobStatus r = f.get(5, TimeUnit.SECONDS);
                    if (r == null) {
                        conflicts++;
                    } else {
                        wins++;
                        winner = r;
                    }
                }
                assertEquals(1, wins);
                assertEquals(1, conflicts);
                assertEquals(winner, s.findJob(id).orElseThrow().getStatus());
            }
        } finally {
            pool.shutdownNow();
        }
    }
}
