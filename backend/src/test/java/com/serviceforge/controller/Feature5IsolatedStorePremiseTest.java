package com.serviceforge.controller;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.serviceforge.data.MockDataStore;
import com.serviceforge.model.Job;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

/**
 * Feature 5, T-v3: premise check for the seam of AC-34 and AC-37 (recheck 4.4). Everything null-field is stored
 * only in a separate "new MockDataStore()" and never in the Spring bean (A-11, R-7). The Spring bean is only
 * read (its job count) and never written.
 */
@SpringBootTest
class Feature5IsolatedStorePremiseTest {

    @Autowired
    private MockDataStore springStore;

    @Test
    void ADR019_separateStoreSeedsAndAcceptsNullFieldJobs() {
        MockDataStore store = assertDoesNotThrow(MockDataStore::new, "constructible without Spring");
        store.seed();
        System.out.println("T-v3 OBSERVED seeded technicians=" + store.getAllTechnicians().size()
                + " jobs=" + store.getAllJobs().size());
        assertTrue(store.findTechnician(1L).isPresent(), "technician 1 exists after seed()");
        assertEquals(3, store.getAllTechnicians().size());
        assertTrue(store.getAllJobs().size() >= 1, "seed gives jobs");
        for (Job j : store.getAllJobs()) {
            assertNotNull(j, "seeded job is not null");
            assertNotNull(j.getId());
            assertNotNull(j.getTechnicianId());
            assertNotNull(j.getCustomerName());
            assertNotNull(j.getStartTime());
            assertNotNull(j.getEndTime());
            assertNotNull(j.getStatus());
        }
        int before = store.getAllJobs().size();
        Job nullJob = new Job(store.nextJobId(), null, null, null, null, null);
        Job saved = assertDoesNotThrow(() -> store.save(nullJob), "save accepts a null-field Job");
        assertEquals(nullJob, saved);
        assertEquals(before + 1, store.getAllJobs().size());
        List<Job> all = store.getAllJobs();
        Job last = all.get(all.size() - 1);
        assertNotNull(last.getId());
        assertEquals(null, last.getTechnicianId());
        assertEquals(null, last.getCustomerName());
        assertEquals(null, last.getStartTime());
        assertEquals(null, last.getEndTime());
        assertEquals(null, last.getStatus());
        System.out.println("T-v3 OBSERVED null-field job saved; separate store jobs " + before + " -> "
                + store.getAllJobs().size());
    }

    @Test
    void ADR019_separateStoreSharesNoStateWithSpringBean() {
        int beanBefore = springStore.getAllJobs().size();
        MockDataStore store = new MockDataStore();
        store.seed();
        Long idBefore = store.nextJobId();
        store.save(new Job(idBefore, null, null, null, null, null));
        store.save(new Job(store.nextJobId(), null, null, null, null, null));
        int beanAfter = springStore.getAllJobs().size();
        System.out.println("T-v3 OBSERVED bean jobs before=" + beanBefore + " after=" + beanAfter
                + "; separate store jobs=" + store.getAllJobs().size());
        assertEquals(beanBefore, beanAfter, "the bean's job count is unchanged");
        assertTrue(store != springStore);
        assertTrue(springStore.getAllJobs().stream().noneMatch(j -> j != null && j.getTechnicianId() == null),
                "no null-field job in the bean");
    }
}