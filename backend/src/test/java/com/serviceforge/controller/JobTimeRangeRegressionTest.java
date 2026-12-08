package com.serviceforge.controller;

import com.serviceforge.data.MockDataStore;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;

import static org.hamcrest.Matchers.containsString;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Regression for BUG-002 (pipeline/bugs/bug-002-job-time-range-validation.md), approved Option B.
 * Test names carry the bug record's acceptance-criterion IDs (AC-1 to AC-4).
 *
 * Full Spring context, so the real application-wide error handling is exercised. Each test uses
 * its own far-future date so tests do not depend on order or on each other's saved jobs.
 */
@SpringBootTest
@AutoConfigureMockMvc
class JobTimeRangeRegressionTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private MockDataStore dataStore;

    @Test
    void BUG002_AC1_endBeforeStartReturns400ApiErrorNamingTimeRangeAndSavesNothing() throws Exception {
        int before = dataStore.getAllJobs().size();

        postJob("2031-03-01T12:00:00", "2031-03-01T10:00:00")
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message", containsString("time range")));

        assertEquals(before, dataStore.getAllJobs().size(), "AC-1: job count must be unchanged");
    }

    @Test
    void BUG002_AC2_endEqualToStartReturns400ApiErrorNamingTimeRangeAndSavesNothing() throws Exception {
        int before = dataStore.getAllJobs().size();

        postJob("2031-03-02T12:00:00", "2031-03-02T12:00:00")
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message", containsString("time range")));

        assertEquals(before, dataStore.getAllJobs().size(), "AC-2: job count must be unchanged");
    }

    @Test
    void BUG002_AC3_endOneMinuteAfterStartReturns201() throws Exception {
        int before = dataStore.getAllJobs().size();

        postJob("2031-03-03T12:00:00", "2031-03-03T12:01:00")
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.technicianId").value(3));

        assertEquals(before + 1, dataStore.getAllJobs().size(), "AC-3: job must be saved");
    }

    @Test
    void BUG002_AC4_jobCrossingMidnightReturns201() throws Exception {
        int before = dataStore.getAllJobs().size();

        postJob("2031-03-04T23:30:00", "2031-03-05T00:30:00")
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.technicianId").value(3));

        assertEquals(before + 1, dataStore.getAllJobs().size(), "AC-4: job must be saved");
    }

    // ---- F1-TR-5: error precedence 404 > 400 > 409; nothing saved -------------------------------

    @Test
    void F1_TR_5_unknownTechnicianAndInvalidRangeReturns404Not400AndSavesNothing() throws Exception {
        int before = dataStore.getAllJobs().size();

        postJobFor(9999, "2031-04-01T12:00:00", "2031-04-01T10:00:00")
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.message", containsString("9999")));

        assertEquals(before, dataStore.getAllJobs().size(), "F1-TR-5: job count must be unchanged");
    }

    @Test
    void F1_TR_5_unknownTechnicianAndEqualStartEndReturns404Not400AndSavesNothing() throws Exception {
        int before = dataStore.getAllJobs().size();

        postJobFor(9999, "2031-04-02T12:00:00", "2031-04-02T12:00:00")
                .andExpect(status().isNotFound());

        assertEquals(before, dataStore.getAllJobs().size(), "F1-TR-5: job count must be unchanged");
    }

    @Test
    void F1_TR_5_invalidRangeThatOverlapsExistingJobReturns400Not409AndSavesNothing() throws Exception {
        postJobFor(3, "2031-04-03T09:00:00", "2031-04-03T11:00:00").andExpect(status().isCreated());
        int before = dataStore.getAllJobs().size();

        // end before start, and the slot touches the existing 09:00-11:00 booking
        postJobFor(3, "2031-04-03T10:30:00", "2031-04-03T09:30:00")
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message", containsString("time range")));
        // end equal to start, inside the existing booking
        postJobFor(3, "2031-04-03T10:00:00", "2031-04-03T10:00:00")
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message", containsString("time range")));

        assertEquals(before, dataStore.getAllJobs().size(), "F1-TR-5: job count must be unchanged");
    }

    @Test
    void F1_TR_5_validRangeThatOverlapsExistingJobStillReturns409AndSavesNothing() throws Exception {
        postJobFor(3, "2031-04-04T09:00:00", "2031-04-04T11:00:00").andExpect(status().isCreated());
        int before = dataStore.getAllJobs().size();

        postJobFor(3, "2031-04-04T10:00:00", "2031-04-04T12:00:00")
                .andExpect(status().isConflict());

        assertEquals(before, dataStore.getAllJobs().size(), "F1-TR-5: job count must be unchanged");
    }

    private ResultActions postJob(String start, String end) throws Exception {
        return postJobFor(3, start, end);
    }

    private ResultActions postJobFor(long technicianId, String start, String end) throws Exception {
        return mockMvc.perform(post("/api/jobs")
                .contentType(MediaType.APPLICATION_JSON)
                .content("""
                        {"technicianId": %d, "customerName": "Regression Customer",
                         "startTime": "%s", "endTime": "%s"}
                        """.formatted(technicianId, start, end)));
    }
}
