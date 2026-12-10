package com.serviceforge.controller;

import com.serviceforge.data.MockDataStore;
import com.serviceforge.dto.JobStatusRequest;
import com.serviceforge.exception.ConflictException;
import com.serviceforge.exception.InvalidRequestException;
import com.serviceforge.exception.NotFoundException;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import com.serviceforge.service.PartsReservationService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.ResponseEntity;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Developer's own unit tests for T-3 (Feature 3). Tagged F3U_, so they are not independent tests.
 * They call the controller directly, with no Spring context.
 */
class JobStatusControllerTest {

    private JobStatusController controller;

    @BeforeEach
    void setUp() {
        MockDataStore store = new MockDataStore();
        store.seed();
        controller = new JobStatusController(new PartsReservationService(store));
    }

    private static JobStatusRequest body(Object status) {
        JobStatusRequest request = new JobStatusRequest();
        request.setStatus(status);
        return request;
    }

    @Test
    void F3U_AC_1_completedClosesScheduledJobWith200() {
        ResponseEntity<Job> response = controller.changeStatus(1L, body("COMPLETED"));
        assertEquals(200, response.getStatusCode().value());
        assertEquals(JobStatus.COMPLETED, response.getBody().getStatus());
    }

    @Test
    void F3U_AC_2_cancelledClosesScheduledJob() {
        assertEquals(JobStatus.CANCELLED,
                controller.changeStatus(2L, body("CANCELLED")).getBody().getStatus());
    }

    @Test
    void F3U_AC_7_rejectedValuesNameStatusAndDoNotEchoTheValue() {
        List<Object> bad = List.of("DONE", "completed", "SCHEDULED", "", "SECRET-VALUE-9", 1, true,
                List.of(), java.util.Map.of());
        for (Object value : bad) {
            InvalidRequestException e = assertThrows(InvalidRequestException.class,
                    () -> controller.changeStatus(1L, body(value)));
            assertTrue(e.getMessage().contains("status"));
            assertFalse(e.getMessage().contains("SECRET-VALUE-9"));
        }
    }

    @Test
    void F3U_AC_8_missingStatusIsRejected() {
        assertThrows(InvalidRequestException.class, () -> controller.changeStatus(1L, body(null)));
    }

    @Test
    void F3U_AC_6_unknownJobIsNotFound() {
        assertThrows(NotFoundException.class, () -> controller.changeStatus(999L, body("COMPLETED")));
    }

    @Test
    void F3U_AC_3_closedJobIsConflict() {
        controller.changeStatus(1L, body("COMPLETED"));
        assertThrows(ConflictException.class, () -> controller.changeStatus(1L, body("CANCELLED")));
    }

    @Test
    void F3U_AC_26_invalidStatusIsRejectedBeforeAnyStateChange() {
        assertThrows(InvalidRequestException.class, () -> controller.changeStatus(1L, body("DONE")));
        assertEquals(JobStatus.COMPLETED, controller.changeStatus(1L, body("COMPLETED")).getBody().getStatus());
    }
}

