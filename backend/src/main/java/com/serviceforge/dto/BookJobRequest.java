package com.serviceforge.dto;

import com.fasterxml.jackson.annotation.JsonIgnore;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.time.LocalDateTime;

public class BookJobRequest {

    @NotNull
    private Long technicianId;

    @NotBlank
    private String customerName;

    @NotNull
    private LocalDateTime startTime;

    @NotNull
    private LocalDateTime endTime;

    private Object priority;

    private boolean prioritySent;

    public Long getTechnicianId() {
        return technicianId;
    }

    public void setTechnicianId(Long technicianId) {
        this.technicianId = technicianId;
    }

    public String getCustomerName() {
        return customerName;
    }

    public void setCustomerName(String customerName) {
        this.customerName = customerName;
    }

    public LocalDateTime getStartTime() {
        return startTime;
    }

    public void setStartTime(LocalDateTime startTime) {
        this.startTime = startTime;
    }

    public LocalDateTime getEndTime() {
        return endTime;
    }

    /** Untyped so the controller can check it by hand (ADR-027); no constraint annotation. */
    public Object getPriority() {
        return priority;
    }

    /** Jackson calls this only when the key is present (also for JSON null), so it records the key. */
    public void setPriority(Object priority) {
        this.priority = priority;
        this.prioritySent = true;
    }

    /** True when the body had a {@code priority} key. Not a JSON property, so the body cannot set it. */
    @JsonIgnore
    public boolean isPrioritySent() {
        return prioritySent;
    }

    public void setEndTime(LocalDateTime endTime) {
        this.endTime = endTime;
    }
}
