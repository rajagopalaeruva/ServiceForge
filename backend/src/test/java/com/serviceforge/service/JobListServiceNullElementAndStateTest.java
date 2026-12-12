package com.serviceforge.service;

import com.serviceforge.data.MockDataStore;
import com.serviceforge.dto.JobPage;
import com.serviceforge.dto.JobSortField;
import com.serviceforge.dto.SortDirection;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.doReturn;
import static org.mockito.Mockito.spy;

/**
 * T-14 (feature 5). Service-level checks written from plan section 2.1 and recheck 4.4.
 * The store is a private instance, never the Spring bean.
 */
class JobListServiceNullElementAndStateTest {

    @Test
    void ADR019_nullElementsInJobListAreSkipped() {
        MockDataStore store = spy(new MockDataStore());
        store.seed();
        List<Job> real = new ArrayList<>(store.getAllJobs());
        assertFalse(real.isEmpty());

        List<Job> withNulls = new ArrayList<>();
        withNulls.add(null);
        withNulls.addAll(real);
        withNulls.add(null);
        doReturn(withNulls).when(store).getAllJobs();

        JobListService service = new JobListService(store);

        JobPage[] holder = new JobPage[1];
        assertDoesNotThrow(() -> holder[0] = service.list(null, null, null, null, 0, 100));
        JobPage page = holder[0];
        assertNotNull(page);
        assertEquals(real.size(), page.getTotalItems());
        assertEquals(real.size(), page.getItems().size());
        for (Job j : page.getItems()) {
            assertNotNull(j);
        }
        for (int i = 0; i < real.size(); i++) {
            assertEquals(real.get(i).getId(), page.getItems().get(i).getId());
        }

        // sorted and filtered calls over the same list also skip the nulls
        assertDoesNotThrow(() -> holder[0] = service.list(JobStatus.SCHEDULED, 1L,
                JobSortField.CUSTOMER_NAME, SortDirection.DESC, 0, 100));
        for (Job j : holder[0].getItems()) {
            assertNotNull(j);
        }
    }

    @Test
    void ADR019_listCallDoesNotChangeStoreState() {
        MockDataStore store = new MockDataStore();
        store.seed();
        assertFalse(store.getAllJobs().isEmpty());
        JobListService service = new JobListService(store);

        Map<Long, JobStatus> before = snapshot(store);
        List<Long> orderBefore = new ArrayList<>(before.keySet());

        service.list(null, null, null, null, 0, 100);
        service.list(null, null, JobSortField.CUSTOMER_NAME, SortDirection.DESC, 0, 100);
        service.list(JobStatus.SCHEDULED, 1L, JobSortField.START_TIME, SortDirection.DESC, 0, 2);
        service.list(JobStatus.COMPLETED, null, JobSortField.STATUS, null, 0, 100);

        Map<Long, JobStatus> after = snapshot(store);
        assertEquals(before, after);
        assertEquals(orderBefore, new ArrayList<>(after.keySet()));
        assertTrue(after.size() > 0);
    }

    private static Map<Long, JobStatus> snapshot(MockDataStore store) {
        Map<Long, JobStatus> copy = new LinkedHashMap<>();
        for (Job j : new ArrayList<>(store.getAllJobs())) {
            copy.put(j.getId(), j.getStatus());
        }
        return copy;
    }
}