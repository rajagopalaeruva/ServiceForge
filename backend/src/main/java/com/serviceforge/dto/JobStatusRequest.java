package com.serviceforge.dto;

/**
 * Body of {@code PATCH /api/jobs/{jobId}/status}. {@code status} is held as an untyped JSON value so
 * that the controller can check it by hand and reject anything but the text COMPLETED or CANCELLED
 * without echoing it (ADR-017). Unknown properties are ignored by the shared Jackson settings.
 */
public class JobStatusRequest {

    private Object status;

    public Object getStatus() {
        return status;
    }

    public void setStatus(Object status) {
        this.status = status;
    }
}
