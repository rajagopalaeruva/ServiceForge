package com.serviceforge.service;

import java.time.Clock;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

import org.springframework.stereotype.Component;

import com.serviceforge.dto.JobSlaResponse;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;

/**
 * Builds the response form of a Job with the derived SLA fields (ADR-018 rules 1 to 3).
 * The deadline is startTime plus 4 hours. A job is breached when the current time is
 * strictly after the deadline and its status is SCHEDULED. Takes no lock.
 */
@Component
public class JobSlaMapper {

    static final long SLA_HOURS = 4;

    private final Clock clock;

    public JobSlaMapper(Clock clock) {
        this.clock = clock;
    }

    /** Maps one job, reading the current time once. */
    public JobSlaResponse toResponse(Job job) {
        return toResponse(job, LocalDateTime.now(clock));
    }

    /** Maps a list with one reading of the current time for every entry. */
    public List<Job> toResponses(List<Job> jobs) {
        LocalDateTime now = LocalDateTime.now(clock);
        List<Job> result = new ArrayList<>(jobs.size());
        for (Job job : jobs) {
            result.add(toResponse(job, now));
        }
        return result;
    }

    private JobSlaResponse toResponse(Job job, LocalDateTime now) {
        JobStatus status = job.getStatus();
        LocalDateTime startTime = job.getStartTime();
        LocalDateTime deadline = startTime.plusHours(SLA_HOURS);
        boolean breached = status == JobStatus.SCHEDULED && now.isAfter(deadline);
        return new JobSlaResponse(job.getId(), job.getTechnicianId(), job.getCustomerName(),
                startTime, job.getEndTime(), status, deadline, breached);
    }
}