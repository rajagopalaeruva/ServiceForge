package com.serviceforge.service;

import com.serviceforge.data.MockDataStore;
import com.serviceforge.dto.PageResponse;
import com.serviceforge.exception.InvalidRequestException;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import com.serviceforge.model.Technician;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Optional;

/**
 * Feature 1 — Technician Availability Calendar.
 *
 * See pipeline/features/feature-1-technician-availability.md for the spec this was built against,
 * and pipeline/decisions/feature-1-decisions.md for the decisions referenced below.
 */
@Service
public class TechnicianAvailabilityService {

    /**
     * Decision (see pipeline/decisions/feature-1-decisions.md): every booked job reserves an
     * additional 45-minute travel buffer on top of its own start/end time, to account for the
     * technician getting to the next job. This is what actually limits how many jobs can be
     * scheduled for one technician in a day — anything reasoning about daily capacity needs
     * this number, not a guess.
     */
    public static final int TRAVEL_BUFFER_MINUTES = 45;

    private final MockDataStore dataStore;

    public TechnicianAvailabilityService(MockDataStore dataStore) {
        this.dataStore = dataStore;
    }

    public List<Technician> getAllTechnicians() {
        return dataStore.getAllTechnicians();
    }

    public Optional<Technician> findTechnician(Long technicianId) {
        return dataStore.findTechnician(technicianId);
    }

    public List<Job> getJobsForTechnician(Long technicianId) {
        return dataStore.getJobsForTechnician(technicianId);
    }

    /**
     * One page of a technician's jobs, ordered by startTime then id (ADR-022).
     * Works on a copy: the store's list is neither sorted nor modified, and no lock is taken.
     * Callers validate page, size and status (ADR-021, ADR-024); size must be at least 1.
     * A null status means no filter (ADR-024). With a status, the copy is filtered first and
     * then sorted, counted and sliced, so totalItems, totalPages and the slice all come from
     * the one filtered list. Each job's volatile status is read once, in the filter step.
     */
    public PageResponse<Job> getJobsPageForTechnician(Long technicianId, int page, int size, JobStatus status) {
        List<Job> copy = new ArrayList<>();
        for (Job job : dataStore.getJobsForTechnician(technicianId)) {
            if (status == null || job.getStatus() == status) {
                copy.add(job);
            }
        }
        copy.sort(Comparator.comparing(Job::getStartTime).thenComparing(Job::getId));

        long totalItems = copy.size();
        int totalPages = (int) ((totalItems + size - 1) / size);
        long offset = (long) page * size;

        List<Job> items = offset >= totalItems
                ? new ArrayList<>()
                : new ArrayList<>(copy.subList((int) offset, (int) Math.min(offset + size, totalItems)));

        return new PageResponse<>(items, page, size, totalItems, totalPages);
    }

    /**
     * Books a new job for a technician.
     * Each job reserves [start, end + travel buffer), allowing the next job at that boundary.
     */
    public Job bookJob(Long technicianId, String customerName, LocalDateTime startTime, LocalDateTime endTime) {
        Technician technician = dataStore.findTechnician(technicianId)
                .orElseThrow(() -> new IllegalArgumentException("No technician with id " + technicianId));

        if (!endTime.isAfter(startTime)) {
            throw new InvalidRequestException("Invalid time range: endTime must be after startTime");
        }

        List<Job> existingJobs = dataStore.getJobsForTechnician(technicianId);
        LocalDateTime bufferedEndTime = endTime.plusMinutes(TRAVEL_BUFFER_MINUTES);

        boolean hasConflict = existingJobs.stream()
                .anyMatch(existing -> startTime.isBefore(
                        existing.getEndTime().plusMinutes(TRAVEL_BUFFER_MINUTES))
                        && existing.getStartTime().isBefore(bufferedEndTime));

        if (hasConflict) {
            throw new IllegalStateException(
                    "Booking conflicts with an existing job for technician " + technician.getName()
                            + ", including the " + TRAVEL_BUFFER_MINUTES + "-minute travel buffer");
        }

        Job job = new Job(dataStore.nextJobId(), technicianId, customerName, startTime, endTime, JobStatus.SCHEDULED);
        return dataStore.save(job);
    }
}
