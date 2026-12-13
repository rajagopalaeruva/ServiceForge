package com.serviceforge.controller;

import com.serviceforge.dto.ApiError;
import com.serviceforge.dto.PageResponse;
import com.serviceforge.exception.InvalidRequestException;
import com.serviceforge.exception.NotFoundException;
import jakarta.servlet.http.HttpServletRequest;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import com.serviceforge.model.Technician;
import com.serviceforge.service.TechnicianAvailabilityService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.math.BigInteger;
import java.util.List;
import java.util.regex.Pattern;

@RestController
@RequestMapping("/api/technicians")
public class TechnicianController {

    private static final int DEFAULT_PAGE = 0;
    private static final int DEFAULT_SIZE = 20;
    private static final int MIN_SIZE = 1;
    private static final int MAX_SIZE = 100;
    private static final Pattern INTEGER_FORM = Pattern.compile("-?[0-9]+");
    private static final BigInteger INT_MIN = BigInteger.valueOf(Integer.MIN_VALUE);
    private static final BigInteger INT_MAX = BigInteger.valueOf(Integer.MAX_VALUE);

    private final TechnicianAvailabilityService availabilityService;

    public TechnicianController(TechnicianAvailabilityService availabilityService) {
        this.availabilityService = availabilityService;
    }

    @GetMapping
    public ResponseEntity<List<Technician>> getAllTechnicians() {
        return ResponseEntity.ok(availabilityService.getAllTechnicians());
    }

    @GetMapping("/{id}")
    public ResponseEntity<?> getTechnician(@PathVariable Long id) {
        return availabilityService.findTechnician(id)
                .<ResponseEntity<?>>map(ResponseEntity::ok)
                .orElseGet(() -> ResponseEntity.status(404).body(new ApiError("No technician with id " + id)));
    }

    @GetMapping("/{id}/jobs")
    public ResponseEntity<PageResponse<Job>> getJobsForTechnician(@PathVariable Long id, HttpServletRequest request) {
        if (availabilityService.findTechnician(id).isEmpty()) {
            throw new NotFoundException("No technician with id " + id);
        }
        int page = parseIntParam(request.getParameterValues("page"), "page", DEFAULT_PAGE);
        if (page < 0) {
            throw new InvalidRequestException("page must be 0 or greater");
        }
        int size = parseIntParam(request.getParameterValues("size"), "size", DEFAULT_SIZE);
        if (size < MIN_SIZE || size > MAX_SIZE) {
            throw new InvalidRequestException("size must be between " + MIN_SIZE + " and " + MAX_SIZE);
        }
        JobStatus status = parseStatusParam(request.getParameterValues("status"));
        return ResponseEntity.ok(availabilityService.getJobsPageForTechnician(id, page, size, status));
    }

    /**
     * Reads the optional status filter (ADR-024). Absent returns null (no filter). A repeated parameter,
     * even with equal values, or a value that is not exactly a JobStatus name throws
     * InvalidRequestException naming the parameter.
     */
    private static JobStatus parseStatusParam(String[] values) {
        if (values == null || values.length == 0) {
            return null;
        }
        if (values.length > 1) {
            throw new InvalidRequestException("status must be given only once");
        }
        String raw = values[0];
        for (JobStatus candidate : JobStatus.values()) {
            if (candidate.name().equals(raw)) {
                return candidate;
            }
        }
        throw new InvalidRequestException("status must be one of SCHEDULED, COMPLETED, CANCELLED");
    }

    /**
     * Reads one integer query parameter (ADR-021). Absent returns the default; an empty value, a repeated
     * parameter, anything but an optional minus sign and ASCII digits, or a value outside the 32-bit int
     * range throws InvalidRequestException naming the parameter.
     */
    private static int parseIntParam(String[] values, String name, int defaultValue) {
        if (values == null || values.length == 0) {
            return defaultValue;
        }
        if (values.length > 1) {
            throw new InvalidRequestException(name + " must be given only once");
        }
        String raw = values[0];
        if (!INTEGER_FORM.matcher(raw).matches()) {
            throw new InvalidRequestException(name + " must be a whole number");
        }
        BigInteger value = new BigInteger(raw);
        if (value.compareTo(INT_MIN) < 0 || value.compareTo(INT_MAX) > 0) {
            throw new InvalidRequestException(name + " is out of range");
        }
        return value.intValue();
    }
}
