package com.serviceforge.service;

import com.serviceforge.data.MockDataStore;
import com.serviceforge.exception.InvalidRequestException;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import com.serviceforge.model.Priority;
import com.serviceforge.model.SlaCalculator;
import com.serviceforge.model.Technician;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import java.time.Clock;

import java.time.LocalDateTime;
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
    private final Clock clock;

    /** Kept for existing tests (ADR-026 K2); delegates with the system clock. */
    public TechnicianAvailabilityService(MockDataStore dataStore) {
        this(dataStore, SlaCalculator.SYSTEM_CLOCK);
    }

    @Autowired
    public TechnicianAvailabilityService(MockDataStore dataStore, Clock clock) {
        this.dataStore = dataStore;
        this.clock = clock;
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
     * Books a new job for a technician.
     * Each job reserves [start, end + travel buffer), allowing the next job at that boundary.
     */
    public Job bookJob(Long technicianId, String customerName, LocalDateTime startTime, LocalDateTime endTime) {
        return bookJob(technicianId, customerName, startTime, endTime, Priority.P3);
    }
    /** Feature 4: books with a priority; {@code createdAt} and {@code slaDueAt} from the clock (FR-4 to FR-7). */
    public Job bookJob(Long technicianId, String customerName, LocalDateTime startTime, LocalDateTime endTime,
                       Priority priority) {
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

        LocalDateTime createdAt = SlaCalculator.now(clock);
        Job job = new Job(dataStore.nextJobId(), technicianId, customerName, startTime, endTime, JobStatus.SCHEDULED,
                priority, createdAt, SlaCalculator.dueAt(priority, createdAt), null);
        return dataStore.save(job);
    }
}
