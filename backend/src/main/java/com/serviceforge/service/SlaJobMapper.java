package com.serviceforge.service;

import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import com.serviceforge.model.JobView;
import com.serviceforge.model.SlaCalculator;
import com.serviceforge.model.SlaState;
import java.time.Clock;
import java.time.LocalDateTime;
import org.springframework.stereotype.Component;

/**
 * The one place a stored {@link Job} becomes a response with {@code slaState} (ADR-025 J2). Reads
 * {@code status} once, then {@code closedAt} once (DR-2 snapshot rule), and "now" once per job
 * (ADR-026). Takes no lock and writes nothing (NFR-4).
 */
@Component
public class SlaJobMapper {

    private final Clock clock;

    public SlaJobMapper(Clock clock) {
        this.clock = clock;
    }

    public JobView toView(Job job) {
        JobStatus status = job.getStatus();
        LocalDateTime closedAt = null;
        if (status != JobStatus.SCHEDULED) {
            closedAt = job.getClosedAt();
            if (closedAt == null) {
                closedAt = job.getEndTime();
            }
        }
        LocalDateTime now = SlaCalculator.now(clock);
        SlaState state = SlaCalculator.state(status, now, job.getCreatedAt(), job.getSlaDueAt(), closedAt);
        return new JobView(job, status, closedAt, state);
    }
}