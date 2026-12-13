package com.serviceforge.service;

import com.serviceforge.data.MockDataStore;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Feature 6, u-1: AC-18 and AC-30 on a store instance of their own (plan section 2.6), calling the
 * service paging method of ADR-022: getJobsPageForTechnician(Long technicianId, int page, int size).
 * Technician 3 has no seeded jobs, so the inserted jobs are the only ones. Nothing is shared.
 */
class F6TechnicianJobsPagingOwnStoreTest {

    private MockDataStore store;
    private TechnicianAvailabilityService service;

    @BeforeEach
    void setUp() {
        store = new MockDataStore();
        store.seed();
        service = new TechnicianAvailabilityService(store);
    }

    @Test
    void F6_AC_18_ac18_equalStartTimesAreOrderedByIdAscending() {
        LocalDateTime start = LocalDateTime.of(2041, 5, 1, 9, 0);
        long a = store.nextJobId();
        long b = store.nextJobId();
        // Insert the higher id first so insertion order cannot explain the result.
        store.save(new Job(b, 3L, "B", start, start.plusHours(1), JobStatus.SCHEDULED));
        store.save(new Job(a, 3L, "A", start, start.plusHours(1), JobStatus.SCHEDULED));

        var page = service.getJobsPageForTechnician(3L, 0, 20, null);

        assertEquals(2, page.getItems().size());
        assertEquals(a, page.getItems().get(0).getId());
        assertEquals(b, page.getItems().get(1).getId());

        var size1Page0 = service.getJobsPageForTechnician(3L, 0, 1, null);
        var size1Page1 = service.getJobsPageForTechnician(3L, 1, 1, null);
        assertEquals(a, size1Page0.getItems().get(0).getId());
        assertEquals(b, size1Page1.getItems().get(0).getId());
    }

    @Test
    void F6_AC_30_ac30_totalItemsCountsEveryStatus() {
        LocalDateTime d = LocalDateTime.of(2041, 6, 1, 9, 0);
        store.save(new Job(store.nextJobId(), 3L, "S", d, d.plusHours(1), JobStatus.SCHEDULED));
        store.save(new Job(store.nextJobId(), 3L, "C", d.plusDays(1), d.plusDays(1).plusHours(1), JobStatus.COMPLETED));
        store.save(new Job(store.nextJobId(), 3L, "X", d.plusDays(2), d.plusDays(2).plusHours(1), JobStatus.CANCELLED));

        var page = service.getJobsPageForTechnician(3L, 0, 20, null);

        assertEquals(3, page.getTotalItems());
        assertEquals(3, page.getItems().size());
        assertEquals(1, page.getTotalPages());
    }
}
