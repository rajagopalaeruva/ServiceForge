package com.serviceforge.dto;

import java.time.LocalDateTime;

import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;

/**
 * Response form of a Job: the six Job fields plus the derived SLA fields (ADR-018 rule 3).
 * The values are computed by JobSlaMapper; nothing here is stored.
 */
public class JobSlaResponse extends Job {

    private final LocalDateTime slaDeadline;
    private final boolean slaBreached;

    public JobSlaResponse(Long id, Long technicianId, String customerName,
                          LocalDateTime startTime, LocalDateTime endTime, JobStatus status,
                          LocalDateTime slaDeadline, boolean slaBreached) {
        super(id, technicianId, customerName, startTime, endTime, status);
        this.slaDeadline = slaDeadline;
        this.slaBreached = slaBreached;
    }

    public LocalDateTime getSlaDeadline() {
        return slaDeadline;
    }

    public boolean isSlaBreached() {
        return slaBreached;
    }
}