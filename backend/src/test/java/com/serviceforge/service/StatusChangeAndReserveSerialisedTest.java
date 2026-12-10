package com.serviceforge.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.serviceforge.data.MockDataStore;
import com.serviceforge.dto.ReservationLineRequest;
import com.serviceforge.dto.ReserveRequest;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import com.serviceforge.model.Reservation;
import org.junit.jupiter.api.Test;

import java.lang.reflect.Field;
import java.time.LocalDateTime;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.locks.ReentrantLock;

/**
 * ADR-016 Confirmation: a status change and a reservation for the same job are serialised.
 * A Job subclass holds reserve at its status read; a status change for the same job starts on a
 * second thread and must not complete until reserve returns. Then the reservation is kept and the
 * job is closed. Latches and timeouts only.
 */
class StatusChangeAndReserveSerialisedTest {

    private static final long TIMEOUT_SECONDS = 10;

    static class BlockingJob extends Job {
        final Thread owner;
        final CountDownLatch readReached = new CountDownLatch(1);
        final CountDownLatch release = new CountDownLatch(1);

        BlockingJob(Long id, Thread owner) {
            super(id, 1L, "Serialisation customer", LocalDateTime.of(2030, 1, 1, 9, 0),
                    LocalDateTime.of(2030, 1, 1, 10, 0), JobStatus.SCHEDULED);
            this.owner = owner;
        }

        @Override
        public JobStatus getStatus() {
            if (Thread.currentThread() == owner && readReached.getCount() > 0) {
                readReached.countDown();
                try {
                    if (!release.await(TIMEOUT_SECONDS, TimeUnit.SECONDS)) {
                        throw new IllegalStateException("release latch timed out");
                    }
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                    throw new IllegalStateException(e);
                }
            }
            return super.getStatus();
        }
    }

    @Test
    void ADR016_statusChangeWaitsForReserveOnTheSameJob() throws Exception {
        MockDataStore store = new MockDataStore();
        store.seed();
        PartsReservationService service = new PartsReservationService(store);

        Field field = PartsReservationService.class.getDeclaredField("lock");
        field.setAccessible(true);
        ReentrantLock lock = (ReentrantLock) field.get(service);

        ReservationLineRequest line = new ReservationLineRequest();
        line.setPartId(1L);
        line.setQuantity(1);
        ReserveRequest request = new ReserveRequest();
        request.setLines(List.of(line));

        ExecutorService pool = Executors.newFixedThreadPool(2);
        try {
            CountDownLatch reserveThreadKnown = new CountDownLatch(1);
            Thread[] reserveThread = new Thread[1];
            Long jobId = store.nextJobId();

            // The reserve task registers its own thread as the blocking owner before reserving.
            BlockingJobHolder holder = new BlockingJobHolder();
            Future<?> reserveFuture = pool.submit(() -> {
                reserveThread[0] = Thread.currentThread();
                BlockingJob job = new BlockingJob(jobId, Thread.currentThread());
                holder.job = job;
                store.save(job);
                reserveThreadKnown.countDown();
                return service.reserve(jobId, request);
            });
            assertTrue(reserveThreadKnown.await(TIMEOUT_SECONDS, TimeUnit.SECONDS), "job was saved");
            BlockingJob job = holder.job;
            assertTrue(job.readReached.await(TIMEOUT_SECONDS, TimeUnit.SECONDS),
                    "reserve reached its status read");
            assertTrue(lock.isLocked(), "reserve holds the service lock at its status read");

            // Status change for the same job on a second thread.
            Future<Job> changeFuture = pool.submit(() -> service.changeJobStatus(jobId, JobStatus.COMPLETED));

            // Deterministic: wait until the status change is queued on the lock.
            long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(TIMEOUT_SECONDS);
            while (!lock.hasQueuedThreads() && System.nanoTime() < deadline) {
                Thread.onSpinWait();
            }
            assertTrue(lock.hasQueuedThreads(), "the status change is waiting for the service lock");
            assertFalse(changeFuture.isDone(), "status change must not complete while reserve is in progress");
            assertThrows(TimeoutException.class, () -> changeFuture.get(200, TimeUnit.MILLISECONDS),
                    "status change must not complete until reserve returns");
            assertFalse(reserveFuture.isDone(), "reserve is still blocked");

            // Let reserve finish.
            job.release.countDown();
            reserveFuture.get(TIMEOUT_SECONDS, TimeUnit.SECONDS);
            Job changed = changeFuture.get(TIMEOUT_SECONDS, TimeUnit.SECONDS);

            assertEquals(JobStatus.COMPLETED, changed.getStatus(), "the job is closed");
            assertEquals(JobStatus.COMPLETED, store.findJob(jobId).orElseThrow().getStatus());
            List<Reservation> kept = service.getJobReservations(jobId);
            assertEquals(1, kept.size(), "the reservation was kept");
            assertEquals(1L, kept.get(0).getPartId());
            assertEquals(1, kept.get(0).getQuantity());
        } finally {
            pool.shutdownNow();
        }
    }

    private static final class BlockingJobHolder {
        volatile BlockingJob job;
    }
}
