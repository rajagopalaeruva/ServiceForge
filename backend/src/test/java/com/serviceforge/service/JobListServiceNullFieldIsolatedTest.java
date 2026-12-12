package com.serviceforge.service;

import com.serviceforge.data.MockDataStore;
import com.serviceforge.dto.JobPage;
import com.serviceforge.dto.JobSortField;
import com.serviceforge.dto.SortDirection;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * T-17 (feature 5): AC-34, AC-37, EC-32, EC-36 on an isolated store built here (A-11, R-7).
 * Proved on the service, not through GET /api/jobs (owner acceptance OQ-B).
 */
class JobListServiceNullFieldIsolatedTest {

    private static final LocalDateTime T0 = LocalDateTime.of(2031, 3, 1, 8, 0);

    private MockDataStore store;
    private JobListService service;
    private List<Long> seededIds;
    private Long nullAId;
    private Long nullBId;

    @BeforeEach
    void setUp() {
        store = new MockDataStore();
        store.seed();
        seededIds = new ArrayList<>();
        for (Job j : store.getAllJobs()) {
            seededIds.add(j.getId());
        }
        nullAId = store.nextJobId();
        store.save(new Job(nullAId, null, null, null, null, null));
        nullBId = store.nextJobId();
        store.save(new Job(nullBId, null, null, null, null, null));
        service = new JobListService(store);
    }

    private List<Long> ids(JobPage p) {
        List<Long> out = new ArrayList<>();
        for (Job j : p.getItems()) {
            out.add(j.getId());
        }
        return out;
    }

    private void assertNullsLast(JobSortField field, SortDirection dir) {
        JobPage[] holder = new JobPage[1];
        assertDoesNotThrow(() -> holder[0] = service.list(null, null, field, dir, 0, 100));
        List<Long> ids = ids(holder[0]);
        int total = seededIds.size() + 2;
        assertEquals(total, holder[0].getTotalItems());
        assertEquals(total, ids.size());
        assertEquals(nullAId, ids.get(total - 2), field + " " + dir);
        assertEquals(nullBId, ids.get(total - 1), field + " " + dir);
        assertTrue(ids.subList(0, total - 2).containsAll(seededIds), field + " " + dir);
    }

    @Test
    void F5_AC_34_customerNameNullsLastBothDirections() {
        assertNullsLast(JobSortField.CUSTOMER_NAME, SortDirection.ASC);
        assertNullsLast(JobSortField.CUSTOMER_NAME, SortDirection.DESC);
    }

    @Test
    void F5_AC_34_technicianIdNullsLastBothDirections() {
        assertNullsLast(JobSortField.TECHNICIAN_ID, SortDirection.ASC);
        assertNullsLast(JobSortField.TECHNICIAN_ID, SortDirection.DESC);
    }

    @Test
    void F5_AC_34_startTimeNullsLastBothDirections() {
        assertNullsLast(JobSortField.START_TIME, SortDirection.ASC);
        assertNullsLast(JobSortField.START_TIME, SortDirection.DESC);
    }

    @Test
    void F5_AC_34_endTimeNullsLastBothDirections() {
        assertNullsLast(JobSortField.END_TIME, SortDirection.ASC);
        assertNullsLast(JobSortField.END_TIME, SortDirection.DESC);
    }

    @Test
    void F5_AC_34_statusNullsLastBothDirections() {
        assertNullsLast(JobSortField.STATUS, SortDirection.ASC);
        assertNullsLast(JobSortField.STATUS, SortDirection.DESC);
    }

    @Test
    void F5_EC_32_partialNullFieldSortsLastWithIdTieBreak() {
        // jobs with a null in only the sorted field (other fields set)
        Long a = store.nextJobId();
        store.save(new Job(a, 1L, null, T0, T0.plusHours(1), JobStatus.SCHEDULED));
        Long b = store.nextJobId();
        store.save(new Job(b, 2L, null, T0, T0.plusHours(1), JobStatus.COMPLETED));
        for (SortDirection dir : SortDirection.values()) {
            JobPage p = service.list(null, null, JobSortField.CUSTOMER_NAME, dir, 0, 100);
            List<Long> ids = ids(p);
            int n = ids.size();
            assertEquals(seededIds.size() + 4, n);
            // the four null-name jobs are the last four, in id ascending order
            assertEquals(List.of(nullAId, nullBId, a, b), ids.subList(n - 4, n), dir.name());
        }
    }

    @Test
    void F5_AC_37_statusFilterNeverMatchesNullStatusAndDoesNotThrow() {
        Long nullStatus = store.nextJobId();
        store.save(new Job(nullStatus, 1L, "Null Status Co", T0, T0.plusHours(1), null));
        for (JobStatus s : JobStatus.values()) {
            JobPage[] holder = new JobPage[1];
            assertDoesNotThrow(() -> holder[0] = service.list(s, null, null, null, 0, 100));
            List<Long> ids = ids(holder[0]);
            assertFalse(ids.contains(nullStatus), s.name());
            assertFalse(ids.contains(nullAId), s.name());
            assertFalse(ids.contains(nullBId), s.name());
            assertEquals(ids.size(), holder[0].getTotalItems());
        }
    }

    @Test
    void F5_AC_37_technicianFilterNeverMatchesNullTechnicianAndDoesNotThrow() {
        Long nullTech = store.nextJobId();
        store.save(new Job(nullTech, null, "Null Tech Co", T0, T0.plusHours(1), JobStatus.SCHEDULED));
        for (long tech = 1; tech <= 3; tech++) {
            final long t = tech;
            JobPage[] holder = new JobPage[1];
            assertDoesNotThrow(() -> holder[0] = service.list(null, t, null, null, 0, 100));
            List<Long> ids = ids(holder[0]);
            assertFalse(ids.contains(nullTech), "tech " + t);
            assertFalse(ids.contains(nullAId), "tech " + t);
            assertFalse(ids.contains(nullBId), "tech " + t);
        }
    }

    @Test
    void F5_AC_37_noFilterCountsBothNullFieldJobs() {
        Long nullStatus = store.nextJobId();
        store.save(new Job(nullStatus, 1L, "Null Status Co", T0, T0.plusHours(1), null));
        Long nullTech = store.nextJobId();
        store.save(new Job(nullTech, null, "Null Tech Co", T0, T0.plusHours(1), JobStatus.SCHEDULED));
        JobPage p = service.list(null, null, null, null, 0, 100);
        List<Long> ids = ids(p);
        assertEquals(seededIds.size() + 4, p.getTotalItems());
        assertTrue(ids.contains(nullStatus));
        assertTrue(ids.contains(nullTech));
    }

    @Test
    void F5_EC_36_combinedFiltersAndSortWithNullFieldJobsDoNotThrow() {
        Long nullStatus = store.nextJobId();
        store.save(new Job(nullStatus, 1L, "Null Status Co", T0, T0.plusHours(1), null));
        Long nullTech = store.nextJobId();
        store.save(new Job(nullTech, null, "Null Tech Co", T0, T0.plusHours(1), JobStatus.SCHEDULED));
        for (JobStatus s : JobStatus.values()) {
            for (SortDirection dir : SortDirection.values()) {
                JobPage[] holder = new JobPage[1];
                assertDoesNotThrow(() -> holder[0] =
                        service.list(s, 1L, JobSortField.STATUS, dir, 0, 100));
                List<Long> ids = ids(holder[0]);
                assertFalse(ids.contains(nullStatus), s + " " + dir);
                assertFalse(ids.contains(nullTech), s + " " + dir);
            }
        }
    }
}