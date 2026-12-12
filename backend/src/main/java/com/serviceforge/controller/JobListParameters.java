package com.serviceforge.controller;

import com.serviceforge.dto.JobSortField;
import com.serviceforge.dto.SortDirection;
import com.serviceforge.exception.InvalidRequestException;
import com.serviceforge.model.JobStatus;
import java.util.List;
import java.util.regex.Pattern;
import org.springframework.util.MultiValueMap;

/**
 * Strict reader for the six job-list query parameters (ADR-018, recheck 4.1). Names are
 * case-sensitive and other names are never looked up. Messages name the parameter and never
 * echo the value. Invalid input raises InvalidRequestException (ADR-004).
 */
public final class JobListParameters {

    public static final int DEFAULT_PAGE = 0;
    public static final int DEFAULT_SIZE = 20;
    public static final int MAX_SIZE = 100;

    private static final Pattern NUMBER = Pattern.compile("0|-?[1-9][0-9]*");

    private final JobStatus status;
    private final Long technicianId;
    private final int page;
    private final int size;
    private final JobSortField sortBy;
    private final SortDirection sortDir;

    private JobListParameters(JobStatus status, Long technicianId, int page, int size,
                              JobSortField sortBy, SortDirection sortDir) {
        this.status = status;
        this.technicianId = technicianId;
        this.page = page;
        this.size = size;
        this.sortBy = sortBy;
        this.sortDir = sortDir;
    }

    public static JobListParameters from(MultiValueMap<String, String> raw) {
        String statusText = single(raw, "status");
        JobStatus status = null;
        if (statusText != null) {
            try {
                status = JobStatus.valueOf(statusText);
            } catch (IllegalArgumentException e) {
                throw invalid("status");
            }
        }

        String techText = single(raw, "technicianId");
        Long technicianId = techText == null ? null : parseLong("technicianId", techText);

        String pageText = single(raw, "page");
        int page = DEFAULT_PAGE;
        if (pageText != null) {
            long v = parseLong("page", pageText);
            if (v < 0 || v > Integer.MAX_VALUE) {
                throw invalid("page");
            }
            page = (int) v;
        }

        String sizeText = single(raw, "size");
        int size = DEFAULT_SIZE;
        if (sizeText != null) {
            long v = parseLong("size", sizeText);
            if (v < 1 || v > MAX_SIZE) {
                throw invalid("size");
            }
            size = (int) v;
        }

        String sortByText = single(raw, "sortBy");
        JobSortField sortBy = null;
        if (sortByText != null) {
            sortBy = switch (sortByText) {
                case "id" -> JobSortField.ID;
                case "technicianId" -> JobSortField.TECHNICIAN_ID;
                case "customerName" -> JobSortField.CUSTOMER_NAME;
                case "startTime" -> JobSortField.START_TIME;
                case "endTime" -> JobSortField.END_TIME;
                case "status" -> JobSortField.STATUS;
                default -> throw invalid("sortBy");
            };
        }

        String sortDirText = single(raw, "sortDir");
        SortDirection sortDir = null;
        if (sortDirText != null) {
            sortDir = switch (sortDirText) {
                case "asc" -> SortDirection.ASC;
                case "desc" -> SortDirection.DESC;
                default -> throw invalid("sortDir");
            };
        }

        return new JobListParameters(status, technicianId, page, size, sortBy, sortDir);
    }

    /** Null when absent; 400 when repeated or empty. */
    private static String single(MultiValueMap<String, String> raw, String name) {
        if (!raw.containsKey(name)) {
            return null;
        }
        List<String> values = raw.get(name);
        if (values == null || values.size() != 1) {
            throw invalid(name);
        }
        String value = values.get(0);
        if (value == null || value.isEmpty()) {
            throw invalid(name);
        }
        return value;
    }

    private static long parseLong(String name, String text) {
        if (!NUMBER.matcher(text).matches()) {
            throw invalid(name);
        }
        try {
            return Long.parseLong(text);
        } catch (NumberFormatException e) {
            throw invalid(name);
        }
    }

    private static InvalidRequestException invalid(String name) {
        return new InvalidRequestException("Invalid value for parameter '" + name + "'");
    }

    public JobStatus getStatus() {
        return status;
    }

    public Long getTechnicianId() {
        return technicianId;
    }

    public int getPage() {
        return page;
    }

    public int getSize() {
        return size;
    }

    public JobSortField getSortBy() {
        return sortBy;
    }

    public SortDirection getSortDir() {
        return sortDir;
    }
}