package com.serviceforge.service;

import com.serviceforge.data.MockDataStore;
import com.serviceforge.dto.JobPage;
import com.serviceforge.dto.JobSortField;
import com.serviceforge.dto.SortDirection;
import com.serviceforge.exception.NotFoundException;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import org.springframework.stereotype.Service;

/**
 * Feature 5, job list (ADR-019, recheck 4.3). Read-only: reads jobs once through getAllJobs(),
 * works on a private copy, takes no lock and never changes the store. The sort parameters are
 * accepted here; the sort step is T-19.
 */
@Service
public class JobListService {

    private final MockDataStore store;

    public JobListService(MockDataStore store) {
        this.store = store;
    }

    /** A job with the status read once (recheck 4.3 (3)). */
    private static final class Entry {
        private final Job job;
        private final JobStatus status;

        private Entry(Job job, JobStatus status) {
            this.job = job;
            this.status = status;
        }
    }

    public JobPage list(JobStatus status, Long technicianId, JobSortField sortBy,
                        SortDirection sortDir, int page, int size) {
        if (technicianId != null && store.findTechnician(technicianId).isEmpty()) {
            throw new NotFoundException("No technician with id " + technicianId);
        }

        List<Job> copy = new ArrayList<>(store.getAllJobs());
        copy.removeIf(j -> j == null);

        List<Entry> entries = new ArrayList<>(copy.size());
        for (Job job : copy) {
            JobStatus s = job.getStatus();
            if (status != null && s != status) {
                continue;
            }
            if (technicianId != null && !technicianId.equals(job.getTechnicianId())) {
                continue;
            }
            entries.add(new Entry(job, s));
        }

        entries.sort(comparator(sortBy == null ? JobSortField.ID : sortBy,
                sortDir == null ? SortDirection.ASC : sortDir));

        long totalItems = entries.size();
        int totalPages = totalItems == 0 ? 0 : (int) ((totalItems + size - 1) / size);
        long start = (long) page * size;
        List<Job> items = new ArrayList<>();
        if (start < totalItems) {
            long end = Math.min(start + size, totalItems);
            for (int i = (int) start; i < end; i++) {
                items.add(entries.get(i).job);
            }
        }
        return new JobPage(items, page, size, totalItems, totalPages);
    }

    /**
     * One code path for every case (recheck 4.2): value comparison of the chosen field, direction
     * applied to that comparison only, nulls after every non-null value in both directions, then
     * id ascending.
     */
    private static Comparator<Entry> comparator(JobSortField field, SortDirection dir) {
        Comparator<Long> idOrder = Comparator.nullsLast(Comparator.<Long>naturalOrder());
        return (a, b) -> {
            Comparable<Object> ka = key(field, a);
            Comparable<Object> kb = key(field, b);
            if (ka != null || kb != null) {
                if (ka == null) {
                    return 1;
                }
                if (kb == null) {
                    return -1;
                }
                int c = ka.compareTo(kb);
                if (dir == SortDirection.DESC) {
                    c = Integer.compare(0, c);
                }
                if (c != 0) {
                    return c;
                }
            }
            return idOrder.compare(a.job.getId(), b.job.getId());
        };
    }

    @SuppressWarnings("unchecked")
    private static Comparable<Object> key(JobSortField field, Entry e) {
        Object v = switch (field) {
            case ID -> e.job.getId();
            case TECHNICIAN_ID -> e.job.getTechnicianId();
            case CUSTOMER_NAME -> e.job.getCustomerName();
            case START_TIME -> e.job.getStartTime();
            case END_TIME -> e.job.getEndTime();
            case STATUS -> e.status;
        };
        return (Comparable<Object>) v;
    }
}