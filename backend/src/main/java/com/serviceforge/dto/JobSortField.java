package com.serviceforge.dto;

/** The six fields a job list can be sorted by (Feature 5, FR-19, spec A-8). Constants only. */
public enum JobSortField {
    ID,
    TECHNICIAN_ID,
    CUSTOMER_NAME,
    START_TIME,
    END_TIME,
    STATUS
}