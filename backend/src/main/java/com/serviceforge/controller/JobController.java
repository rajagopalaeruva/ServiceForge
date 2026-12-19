package com.serviceforge.controller;

import com.serviceforge.dto.ApiError;
import com.serviceforge.dto.BookJobRequest;
import com.serviceforge.exception.InvalidRequestException;
import com.serviceforge.model.Job;
import com.serviceforge.model.Priority;
import com.serviceforge.model.SlaCalculator;
import com.serviceforge.service.SlaJobMapper;
import com.serviceforge.service.TechnicianAvailabilityService;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/jobs")
public class JobController {

    static final String PRIORITY_MESSAGE = "priority must be P1, P2 or P3";

    private final TechnicianAvailabilityService availabilityService;
    private final SlaJobMapper mapper;

    /** Kept for existing tests (ADR-026 K2); builds a mapper on the system clock. */
    public JobController(TechnicianAvailabilityService availabilityService) {
        this(availabilityService, new SlaJobMapper(SlaCalculator.SYSTEM_CLOCK));
    }

    @Autowired
    public JobController(TechnicianAvailabilityService availabilityService, SlaJobMapper mapper) {
        this.availabilityService = availabilityService;
        this.mapper = mapper;
    }

    @PostMapping
    public ResponseEntity<?> bookJob(@Valid @RequestBody BookJobRequest request) {
        Priority priority = parsePriority(request);
        try {
            Job job = availabilityService.bookJob(
                    request.getTechnicianId(),
                    request.getCustomerName(),
                    request.getStartTime(),
                    request.getEndTime(),
                    priority);
            return ResponseEntity.status(201).body(mapper.toView(job));
        } catch (IllegalArgumentException e) {
            return ResponseEntity.status(404).body(new ApiError(e.getMessage()));
        } catch (IllegalStateException e) {
            return ResponseEntity.status(409).body(new ApiError(e.getMessage()));
        }
    }

    /** ADR-027: missing key gives P3; only the exact text P1, P2 or P3 is accepted; never echoes the value. */
    static Priority parsePriority(BookJobRequest request) {
        if (!request.isPrioritySent()) {
            return Priority.P3;
        }
        Object value = request.getPriority();
        if ("P1".equals(value)) {
            return Priority.P1;
        }
        if ("P2".equals(value)) {
            return Priority.P2;
        }
        if ("P3".equals(value)) {
            return Priority.P3;
        }
        throw new InvalidRequestException(PRIORITY_MESSAGE);
    }
}