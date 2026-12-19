package com.serviceforge.controller;

import com.serviceforge.dto.JobStatusRequest;
import com.serviceforge.exception.InvalidRequestException;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import com.serviceforge.model.SlaCalculator;
import com.serviceforge.service.PartsReservationService;
import com.serviceforge.service.SlaJobMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

/**
 * Feature 3 endpoint: close a SCHEDULED job as COMPLETED or CANCELLED (plan section 2.1). The
 * {@code jobId} parameter is declared before the body so that a bad id is reported first (FR-9,
 * ADR-017). Errors are not caught here; {@link ApiExceptionHandler} maps them (ADR-004).
 */
@RestController
public class JobStatusController {

    private final PartsReservationService reservationService;
    private final SlaJobMapper mapper;

    /** Kept for existing tests (ADR-026 K2); builds a mapper on the system clock. */
    public JobStatusController(PartsReservationService reservationService) {
        this(reservationService, new SlaJobMapper(SlaCalculator.SYSTEM_CLOCK));
    }

    @Autowired
    public JobStatusController(PartsReservationService reservationService, SlaJobMapper mapper) {
        this.reservationService = reservationService;
        this.mapper = mapper;
    }

    @PatchMapping("/api/jobs/{jobId}/status")
    public ResponseEntity<Job> changeStatus(@PathVariable Long jobId,
                                            @RequestBody JobStatusRequest request) {
        return ResponseEntity.ok(mapper.toView(reservationService.changeJobStatus(jobId, parseTarget(request))));
    }

    /** Accepts only the text COMPLETED or CANCELLED; the message names the field, not the value. */
    static JobStatus parseTarget(JobStatusRequest request) {
        Object value = request.getStatus();
        if ("COMPLETED".equals(value)) {
            return JobStatus.COMPLETED;
        }
        if ("CANCELLED".equals(value)) {
            return JobStatus.CANCELLED;
        }
        throw new InvalidRequestException("status must be COMPLETED or CANCELLED");
    }
}
