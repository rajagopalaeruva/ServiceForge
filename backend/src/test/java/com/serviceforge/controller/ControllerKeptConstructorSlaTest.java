package com.serviceforge.controller;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.time.LocalDateTime;
import java.util.List;

import org.junit.jupiter.api.Test;
import org.springframework.http.ResponseEntity;

import com.serviceforge.data.MockDataStore;
import com.serviceforge.dto.BookJobRequest;
import com.serviceforge.dto.JobSlaResponse;
import com.serviceforge.dto.JobStatusRequest;
import com.serviceforge.model.Job;
import com.serviceforge.service.PartsReservationService;
import com.serviceforge.service.TechnicianAvailabilityService;

/**
 * Developer's unit tests for the kept one-argument public constructors (ADR-018 rule 4): a
 * hand-built controller returns the SLA fields computed from the system clock. Each test has its
 * own store and uses a start time far in the past (breached) or far in the future (not breached).
 */
class ControllerKeptConstructorSlaTest {

    private static final LocalDateTime PAST = LocalDateTime.of(2001, 2, 3, 9, 0);
    private static final LocalDateTime FUTURE = LocalDateTime.of(2999, 2, 3, 9, 0);

    private static BookJobRequest request(LocalDateTime start) {
        BookJobRequest r = new BookJobRequest();
        r.setTechnicianId(1L);
        r.setCustomerName("Kept Ctor");
        r.setStartTime(start);
        r.setEndTime(start.plusHours(1));
        return r;
    }

    private static MockDataStore seededStore() {
        MockDataStore store = new MockDataStore();
        store.seed();
        return store;
    }

    private static void assertSla(Object body, LocalDateTime start, boolean breached) {
        JobSlaResponse r = assertInstanceOf(JobSlaResponse.class, body);
        assertEquals(start.plusHours(4), r.getSlaDeadline());
        assertEquals(breached, r.isSlaBreached());
    }

    @Test
    void F4U_AC_14_handBuiltJobControllerReturnsSlaFieldsFromSystemClock() {
        TechnicianAvailabilityService service = new TechnicianAvailabilityService(seededStore());
        JobController controller = new JobController(service);
        ResponseEntity<?> past = controller.bookJob(request(PAST));
        assertEquals(201, past.getStatusCode().value());
        assertSla(past.getBody(), PAST, true);
        ResponseEntity<?> future = controller.bookJob(request(FUTURE));
        assertEquals(201, future.getStatusCode().value());
        assertSla(future.getBody(), FUTURE, false);
    }

    @Test
    void F4U_AC_14_handBuiltTechnicianControllerListsJobsWithSlaFields() {
        TechnicianAvailabilityService service = new TechnicianAvailabilityService(seededStore());
        new JobController(service).bookJob(request(PAST));
        TechnicianController controller = new TechnicianController(service);
        ResponseEntity<?> response = controller.getJobsForTechnician(1L);
        assertEquals(200, response.getStatusCode().value());
        List<?> jobs = assertInstanceOf(List.class, response.getBody());
        assertFalse(jobs.isEmpty());
        boolean foundBooked = false;
        for (Object o : jobs) {
            JobSlaResponse r = assertInstanceOf(JobSlaResponse.class, o);
            assertEquals(r.getStartTime().plusHours(4), r.getSlaDeadline());
            if (PAST.equals(r.getStartTime())) {
                foundBooked = true;
                assertTrue(r.isSlaBreached());
            }
        }
        assertTrue(foundBooked, "the booked job is in the list");
    }

    @Test
    void F4U_AC_14_handBuiltJobStatusControllerReturnsSlaFieldsAndClearsBreachWhenClosed() {
        MockDataStore store = seededStore();
        TechnicianAvailabilityService service = new TechnicianAvailabilityService(store);
        Job booked = (Job) new JobController(service).bookJob(request(PAST)).getBody();
        JobStatusController controller = new JobStatusController(new PartsReservationService(store));
        JobStatusRequest body = new JobStatusRequest();
        body.setStatus("COMPLETED");
        ResponseEntity<Job> response = controller.changeStatus(booked.getId(), body);
        assertEquals(200, response.getStatusCode().value());
        assertSla(response.getBody(), PAST, false);
    }
}