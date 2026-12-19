package com.serviceforge.model;

import java.time.LocalDateTime;

/** Read-only copy of a stored {@link Job} with the derived {@code slaState} (ADR-025, J2). */
public class JobView extends Job {

    private final SlaState slaState;

    public JobView(Job source, JobStatus status, LocalDateTime closedAt, SlaState slaState) {
        super(source.getId(), source.getTechnicianId(), source.getCustomerName(),
                source.getStartTime(), source.getEndTime(), status,
                source.getPriority(), source.getCreatedAt(), source.getSlaDueAt(), closedAt);
        this.slaState = slaState;
    }

    public SlaState getSlaState() {
        return slaState;
    }
}
