package com.serviceforge.model;

import java.time.LocalDateTime;
import java.time.temporal.ChronoUnit;

public class Job {

    private final Long id;
    private final Long technicianId;
    private final String customerName;
    private final LocalDateTime startTime;
    private final LocalDateTime endTime;
    private volatile JobStatus status;
    private final Priority priority;
    private final LocalDateTime createdAt;
    private final LocalDateTime slaDueAt;
    private volatile LocalDateTime closedAt;

    /** FR-12 defaults: P3, createdAt one day before startTime, closedAt = endTime for a closed status. */
    public Job(Long id, Long technicianId, String customerName,
               LocalDateTime startTime, LocalDateTime endTime, JobStatus status) {
        this(id, technicianId, customerName, startTime, endTime, status,
                Priority.P3, startTime.minusDays(1).truncatedTo(ChronoUnit.SECONDS),
                SlaCalculator.dueAt(Priority.P3, startTime.minusDays(1)),
                status == JobStatus.COMPLETED || status == JobStatus.CANCELLED ? endTime : null);
    }

    public Job(Long id, Long technicianId, String customerName,
               LocalDateTime startTime, LocalDateTime endTime, JobStatus status,
               Priority priority, LocalDateTime createdAt, LocalDateTime slaDueAt, LocalDateTime closedAt) {
        this.id = id;
        this.technicianId = technicianId;
        this.customerName = customerName;
        this.startTime = startTime;
        this.endTime = endTime;
        this.status = status;
        this.priority = priority;
        this.createdAt = createdAt;
        this.slaDueAt = slaDueAt;
        this.closedAt = closedAt;
    }
    public Long getId() {
        return id;
    }

    public Long getTechnicianId() {
        return technicianId;
    }

    public String getCustomerName() {
        return customerName;
    }

    public LocalDateTime getStartTime() {
        return startTime;
    }

    public LocalDateTime getEndTime() {
        return endTime;
    }

    public JobStatus getStatus() {
        return status;
    }

    public void setStatus(JobStatus status) {
        this.status = status;
    }

    public Priority getPriority() {
        return priority;
    }

    public LocalDateTime getCreatedAt() {
        return createdAt;
    }

    public LocalDateTime getSlaDueAt() {
        return slaDueAt;
    }

    public LocalDateTime getClosedAt() {
        return closedAt;
    }

    public void setClosedAt(LocalDateTime closedAt) {
        this.closedAt = closedAt;
    }
}