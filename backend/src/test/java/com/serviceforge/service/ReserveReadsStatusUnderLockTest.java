package com.serviceforge.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.serviceforge.data.MockDataStore;
import com.serviceforge.dto.ReservationLineRequest;
import com.serviceforge.dto.ReserveRequest;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import org.junit.jupiter.api.Test;

import java.lang.reflect.Field;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.locks.ReentrantLock;

/**
 * ADR-016 Confirmation (premise): reserve reads Job.status while the service lock is held.
 * The status-change operation relies on this to order a status change and a reservation.
 */
class ReserveReadsStatusUnderLockTest {

    static class RecordingJob extends Job {
        final ReentrantLock lock;
        final List<Boolean> heldAtRead = new ArrayList<>();

        RecordingJob(Long id, ReentrantLock lock) {
            super(id, 1L, "Premise customer", LocalDateTime.of(2030, 1, 1, 9, 0),
                    LocalDateTime.of(2030, 1, 1, 10, 0), JobStatus.SCHEDULED);
            this.lock = lock;
        }

        @Override
        public JobStatus getStatus() {
            heldAtRead.add(lock.isHeldByCurrentThread());
            return super.getStatus();
        }
    }

    @Test
    void ADR016_reserveReadsJobStatusWhileHoldingTheServiceLock() throws Exception {
        MockDataStore store = new MockDataStore();
        store.seed();
        PartsReservationService service = new PartsReservationService(store);

        Field field = PartsReservationService.class.getDeclaredField("lock");
        field.setAccessible(true);
        ReentrantLock lock = (ReentrantLock) field.get(service);

        RecordingJob job = new RecordingJob(store.nextJobId(), lock);
        store.save(job);

        ReservationLineRequest line = new ReservationLineRequest();
        line.setPartId(1L);
        line.setQuantity(1);
        ReserveRequest request = new ReserveRequest();
        request.setLines(List.of(line));

        service.reserve(job.getId(), request);

        assertTrue(!job.heldAtRead.isEmpty(), "reserve must read Job.status at least once");
        assertEquals(List.of(), job.heldAtRead.stream().filter(held -> !held).toList(),
                "every read of Job.status inside reserve happens while the lock is held");
    }
}
