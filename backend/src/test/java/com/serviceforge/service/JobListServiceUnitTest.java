package com.serviceforge.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.serviceforge.data.MockDataStore;
import com.serviceforge.dto.JobPage;
import com.serviceforge.dto.JobSortField;
import com.serviceforge.dto.SortDirection;
import com.serviceforge.exception.NotFoundException;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import java.time.LocalDateTime;
import java.util.List;
import java.util.stream.Collectors;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

/** T-4 Developer unit tests for JobListService base behaviour, on a private store. */
class JobListServiceUnitTest {

    private MockDataStore store;
    private JobListService service;

    @BeforeEach
    void setUp() {
        store = new MockDataStore();
        store.seed(); // jobs 1,2 (tech 1), 3 (tech 2), all SCHEDULED
        LocalDateTime t = LocalDateTime.of(2030, 1, 1, 8, 0);
        // ids 4..10: tech 3, alternating COMPLETED and CANCELLED
        for (int i = 0; i < 7; i++) {
            store.save(new Job(store.nextJobId(), 3L, "C" + i, t.plusDays(i), t.plusDays(i).plusHours(1),
                    i % 2 == 0 ? JobStatus.COMPLETED : JobStatus.CANCELLED));
        }
        service = new JobListService(store);
    }

    private static List<Long> ids(JobPage p) {
        return p.getItems().stream().map(Job::getId).collect(Collectors.toList());
    }

    @Test
    void F5U_noFilterReturnsAllInIdOrder() {
        JobPage p = service.list(null, null, null, null, 0, 100);
        assertEquals(10, p.getTotalItems());
        assertEquals(1, p.getTotalPages());
        assertEquals(List.of(1L, 2L, 3L, 4L, 5L, 6L, 7L, 8L, 9L, 10L), ids(p));
    }

    @Test
    void F5U_statusAndTechnicianFiltersCombineWithAnd() {
        assertEquals(List.of(4L, 6L, 8L, 10L), ids(service.list(JobStatus.COMPLETED, null, null, null, 0, 20)));
        assertEquals(List.of(3L), ids(service.list(null, 2L, null, null, 0, 20)));
        assertEquals(List.of(5L, 7L, 9L), ids(service.list(JobStatus.CANCELLED, 3L, null, null, 0, 20)));
        assertEquals(0, service.list(JobStatus.COMPLETED, 1L, null, null, 0, 20).getTotalItems());
    }

    @Test
    void F5U_sliceAndTotalPages() {
        JobPage p = service.list(null, null, null, null, 1, 4);
        assertEquals(List.of(5L, 6L, 7L, 8L), ids(p));
        assertEquals(10, p.getTotalItems());
        assertEquals(3, p.getTotalPages());
        assertEquals(1, p.getPage());
        assertEquals(4, p.getSize());
        assertEquals(List.of(9L, 10L), ids(service.list(null, null, null, null, 2, 4)));
    }

    @Test
    void F5U_pageBeyondEndGivesEmptyItems() {
        JobPage p = service.list(null, null, null, null, 3, 4);
        assertTrue(p.getItems().isEmpty());
        assertEquals(10, p.getTotalItems());
        assertEquals(3, p.getTotalPages());
        JobPage far = service.list(null, null, null, null, Integer.MAX_VALUE, 100);
        assertTrue(far.getItems().isEmpty());
        assertEquals(10, far.getTotalItems());
    }

    @Test
    void F5U_emptyResultHasZeroPages() {
        JobPage p = service.list(JobStatus.COMPLETED, 1L, null, null, 0, 20);
        assertTrue(p.getItems().isEmpty());
        assertEquals(0, p.getTotalItems());
        assertEquals(0, p.getTotalPages());
    }

    @Test
    void F5U_unknownTechnicianIsNotFound() {
        NotFoundException e = assertThrows(NotFoundException.class,
                () -> service.list(null, 99L, null, null, 0, 20));
        assertEquals("No technician with id 99", e.getMessage());
    }

    // ---- T-19 sort tests, on a private store of known jobs (no null fields, T-17 covers nulls) ----

    private JobListService sortService() {
        MockDataStore s = new MockDataStore();
        LocalDateTime t = LocalDateTime.of(2031, 3, 1, 8, 0);
        // id, technicianId, customerName, start offset (h), status
        Object[][] rows = {
            {1L, 2L, "adam", 5, JobStatus.CANCELLED},
            {2L, 10L, "Zed", 3, JobStatus.SCHEDULED},
            {3L, 2L, "Zed", 1, JobStatus.COMPLETED},
            {4L, 1L, "bob", 3, JobStatus.SCHEDULED},
            {10L, 1L, "Amy", 4, JobStatus.COMPLETED},
        };
        for (Object[] r : rows) {
            LocalDateTime st = t.plusHours((Integer) r[3]);
            s.save(new Job((Long) r[0], (Long) r[1], (String) r[2], st, st.plusMinutes(30), (JobStatus) r[4]));
        }
        return new JobListService(s);
    }

    private List<Long> sorted(JobSortField f, SortDirection d) {
        return ids(sortService().list(null, null, f, d, 0, 100));
    }

    @Test
    void F5U_sortDefaultIsIdAscendingNumeric() {
        assertEquals(List.of(1L, 2L, 3L, 4L, 10L), ids(sortService().list(null, null, null, null, 0, 100)));
        assertEquals(List.of(1L, 2L, 3L, 4L, 10L), sorted(JobSortField.ID, SortDirection.ASC));
    }

    @Test
    void F5U_sortIdDescendingPutsTenBeforeTwo() {
        assertEquals(List.of(10L, 4L, 3L, 2L, 1L), sorted(JobSortField.ID, SortDirection.DESC));
    }

    @Test
    void F5U_sortDirWithoutSortByAppliesToId() {
        assertEquals(List.of(10L, 4L, 3L, 2L, 1L), ids(sortService().list(null, null, null, SortDirection.DESC, 0, 100)));
    }

    @Test
    void F5U_sortByWithoutSortDirIsAscending() {
        assertEquals(List.of(4L, 10L, 1L, 3L, 2L), ids(sortService().list(null, null, JobSortField.TECHNICIAN_ID, null, 0, 100)));
    }

    @Test
    void F5U_sortTechnicianIdNumericTiesById() {
        assertEquals(List.of(4L, 10L, 1L, 3L, 2L), sorted(JobSortField.TECHNICIAN_ID, SortDirection.ASC));
        assertEquals(List.of(2L, 1L, 3L, 4L, 10L), sorted(JobSortField.TECHNICIAN_ID, SortDirection.DESC));
    }

    @Test
    void F5U_sortCustomerNameIsCaseSensitive() {
        // "Amy" < "Zed" < "adam" < "bob"; Zed tie (2,3) keeps id ascending in both directions
        assertEquals(List.of(10L, 2L, 3L, 1L, 4L), sorted(JobSortField.CUSTOMER_NAME, SortDirection.ASC));
        assertEquals(List.of(4L, 1L, 2L, 3L, 10L), sorted(JobSortField.CUSTOMER_NAME, SortDirection.DESC));
    }

    @Test
    void F5U_sortStartTimeChronologicalTiesById() {
        // offsets: 1->5, 2->3, 3->1, 4->3, 10->4
        assertEquals(List.of(3L, 2L, 4L, 10L, 1L), sorted(JobSortField.START_TIME, SortDirection.ASC));
        assertEquals(List.of(1L, 10L, 2L, 4L, 3L), sorted(JobSortField.START_TIME, SortDirection.DESC));
    }

    @Test
    void F5U_sortEndTimeChronologicalTiesById() {
        assertEquals(List.of(3L, 2L, 4L, 10L, 1L), sorted(JobSortField.END_TIME, SortDirection.ASC));
        assertEquals(List.of(1L, 10L, 2L, 4L, 3L), sorted(JobSortField.END_TIME, SortDirection.DESC));
    }

    @Test
    void F5U_sortStatusFollowsEnumDeclarationOrder() {
        List<JobStatus> order = new java.util.ArrayList<>();
        for (Job j : sortService().list(null, null, JobSortField.STATUS, SortDirection.ASC, 0, 100).getItems()) {
            order.add(j.getStatus());
        }
        List<JobStatus> expected = new java.util.ArrayList<>(order);
        expected.sort(java.util.Comparator.naturalOrder());
        assertEquals(expected, order);
        List<JobStatus> desc = new java.util.ArrayList<>();
        for (Job j : sortService().list(null, null, JobSortField.STATUS, SortDirection.DESC, 0, 100).getItems()) {
            desc.add(j.getStatus());
        }
        expected.sort(java.util.Comparator.reverseOrder());
        assertEquals(expected, desc);
        // ties by id ascending in both directions
        assertEquals(List.of(2L, 4L), sorted(JobSortField.STATUS, SortDirection.ASC).stream()
                .filter(i -> i == 2L || i == 4L).collect(Collectors.toList()));
        assertEquals(List.of(2L, 4L), sorted(JobSortField.STATUS, SortDirection.DESC).stream()
                .filter(i -> i == 2L || i == 4L).collect(Collectors.toList()));
    }

    @Test
    void F5U_sortIsAppliedBeforeSlice() {
        JobPage p = sortService().list(null, null, JobSortField.ID, SortDirection.DESC, 1, 2);
        assertEquals(List.of(3L, 2L), ids(p));
    }
}