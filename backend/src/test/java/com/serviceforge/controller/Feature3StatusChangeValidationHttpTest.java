package com.serviceforge.controller;

import tools.jackson.databind.JsonNode;
import com.serviceforge.model.JobStatus;
import org.junit.jupiter.api.Test;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MvcResult;

import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;

/**
 * Independent HTTP tests, Feature 3, task T-4: success, validation and error order.
 * Written from the spec 1.1, ADR-017 and plan sections 2.1 and 2.2 only.
 *
 * Every test creates its own jobs and compares against its own before/after reads, so no test
 * depends on order or on seed data.
 */
@SpringBootTest(properties = "serviceforge.test.suite=f3-t4")
@AutoConfigureMockMvc
class Feature3StatusChangeValidationHttpTest extends Feature3HttpSupport {

    // ---------------------------------------------------------------- helpers

    /** Moves a fresh SCHEDULED job with the target and checks the 200 body and the read-back. */
    private void assertSuccessfulMove(String requestBody, String expectedStatus) throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        JsonNode before = jobFromListing(TECH, id);
        int jobsBefore = totalJobs();

        MvcResult r = patchRaw(String.valueOf(id), requestBody);

        assertEquals(200, code(r), "status; body: " + r.getResponse().getContentAsString());
        JsonNode updated = body(r);
        assertEquals(expectedStatus, updated.path("status").asString());
        for (String field : new String[]{"id", "technicianId", "customerName", "startTime", "endTime"}) {
            assertEquals(before.path(field).asString(), updated.path(field).asString(), "response field " + field);
        }
        assertFalse(updated.has("note"), "extra request field must not be returned");
        JsonNode after = jobFromListing(TECH, id);
        assertEquals(expectedStatus, after.path("status").asString(), "listing shows the new status");
        for (String field : new String[]{"id", "technicianId", "customerName", "startTime", "endTime"}) {
            assertEquals(before.path(field).asString(), after.path(field).asString(), "listing field " + field);
        }
        assertFalse(after.has("note"), "extra request field must not be stored");
        assertEquals(jobsBefore, totalJobs(), "number of jobs");
    }

    /** A SCHEDULED job J and a body: 400 naming status, not echoing the value, J unchanged. */
    private void assertBadStatusBody(String requestBody, String rejectedValueOrNull) throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        int jobsBefore = totalJobs();

        MvcResult r = patchRaw(String.valueOf(id), requestBody);

        assertBadRequestNaming(r, "status", rejectedValueOrNull);
        assertEquals("SCHEDULED", statusOf(TECH, id), "job must be unchanged");
        assertEquals(jobsBefore, totalJobs(), "number of jobs");
    }

    /** A SCHEDULED job J and a body: shared "Malformed request body" 400, J unchanged. */
    private void assertMalformedBody(MvcResult sender, long id) throws Exception {
        assertMalformed(sender);
        assertEquals("SCHEDULED", statusOf(TECH, id), "job must be unchanged");
    }

    private MvcResult patchWithContentType(long id, MediaType type, String content) throws Exception {
        return mockMvc.perform(patch("/api/jobs/" + id + "/status").contentType(type).content(content))
                .andReturn();
    }

    private void checkBadJobIds() throws Exception {
        int jobsBefore = totalJobs();
        long id = newJob(JobStatus.SCHEDULED);
        for (String bad : new String[]{"abc", "1.5", "99999999999999999999"}) {
            MvcResult r = patchRaw(bad, "{\"status\": \"COMPLETED\"}");
            assertBadRequestNaming(r, "jobId", null);
        }
        assertEquals("SCHEDULED", statusOf(TECH, id));
        assertEquals(jobsBefore + 1, totalJobs(), "number of jobs (only the one this test created)");
    }

    private void checkJobIdsWithNoJob() throws Exception {
        int jobsBefore = totalJobs();
        for (String id : new String[]{"0", "-1"}) {
            MvcResult r = patchRaw(id, "{\"status\": \"COMPLETED\"}");
            String message = assertApiError(r, 404);
            assertTrue(message.contains(id), "message should name job " + id + ": " + message);
        }
        assertEquals(jobsBefore, totalJobs(), "number of jobs");
    }

    private void checkInvalidBodyBeatsJobState() throws Exception {
        // AC-12: unknown job + invalid body -> 400 naming status, not 404.
        int jobsBefore = totalJobs();
        MvcResult unknown = patchRaw("9999", "{\"status\": \"DONE\"}");
        assertBadRequestNaming(unknown, "status", "DONE");
        assertEquals(jobsBefore, totalJobs(), "number of jobs");
        // AC-25: COMPLETED job + SCHEDULED target -> 400 naming status, not 409.
        long id = newJob(JobStatus.COMPLETED);
        MvcResult closed = patchRaw(String.valueOf(id), "{\"status\": \"SCHEDULED\"}");
        assertBadRequestNaming(closed, "status", null);
        assertEquals("COMPLETED", statusOf(TECH, id));
    }

    private void checkExtraFieldIsIgnored() throws Exception {
        assertSuccessfulMove("{\"status\": \"COMPLETED\", \"note\": \"x\"}", "COMPLETED");
    }

    // ---------------------------------------------------------------- AC: success

    @Test
    void F3_AC_1_scheduledJobMovesToCompleted() throws Exception {
        assertSuccessfulMove("{\"status\": \"COMPLETED\"}", "COMPLETED");
    }

    @Test
    void F3_AC_2_scheduledJobMovesToCancelled() throws Exception {
        assertSuccessfulMove("{\"status\": \"CANCELLED\"}", "CANCELLED");
    }

    @Test
    void F3_AC_29_extraBodyFieldIsIgnored() throws Exception {
        checkExtraFieldIsIgnored();
    }

    @Test
    void F3_AC_30_jobWithEndTimeInThePastCanBeCompleted() throws Exception {
        long id = newJob(TECH, LocalDateTime.of(2020, 1, 6, 9, 0), LocalDateTime.of(2020, 1, 6, 10, 0),
                JobStatus.SCHEDULED);
        MvcResult r = patchStatus(id, "COMPLETED");
        assertEquals(200, code(r), "status; body: " + r.getResponse().getContentAsString());
        assertEquals("COMPLETED", body(r).path("status").asString());
        assertEquals("COMPLETED", statusOf(TECH, id));
    }

    // ---------------------------------------------------------------- AC: invalid status value

    @Test
    void F3_AC_7_scheduledAsTargetIsRejectedWithStatusNamed() throws Exception {
        assertBadStatusBody("{\"status\": \"SCHEDULED\"}", null);
    }

    @Test
    void F3_AC_8_emptyObjectIsRejectedWithStatusNamed() throws Exception {
        assertBadStatusBody("{}", null);
    }

    @Test
    void F3_AC_19_nullStatusIsRejectedWithStatusNamed() throws Exception {
        assertBadStatusBody("{\"status\": null}", null);
    }

    @Test
    void F3_AC_20_emptyStringStatusIsRejectedWithStatusNamed() throws Exception {
        assertBadStatusBody("{\"status\": \"\"}", null);
    }

    @Test
    void F3_AC_21_unknownWordStatusIsRejectedWithStatusNamed() throws Exception {
        assertBadStatusBody("{\"status\": \"DONE\"}", "DONE");
    }

    @Test
    void F3_AC_22_numberStatusIsRejectedWithStatusNamed() throws Exception {
        assertBadStatusBody("{\"status\": 5}", null);
    }

    @Test
    void F3_AC_23_booleanStatusIsRejectedWithStatusNamed() throws Exception {
        assertBadStatusBody("{\"status\": true}", null);
    }

    @Test
    void F3_AC_24_lowerCaseStatusIsRejectedWithStatusNamed() throws Exception {
        assertBadStatusBody("{\"status\": \"completed\"}", "completed");
    }

    // ---------------------------------------------------------------- AC-9: one method per body

    @Test
    void F3_AC_9_noBodyIsMalformed() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        MvcResult r = mockMvc.perform(patch("/api/jobs/" + id + "/status")).andReturn();
        assertMalformedBody(r, id);
    }

    @Test
    void F3_AC_9_emptyBodyWithNoContentTypeIsMalformed() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        MvcResult r = mockMvc.perform(patch("/api/jobs/" + id + "/status").content("")).andReturn();
        assertMalformedBody(r, id);
    }

    @Test
    void F3_AC_9_emptyBodyWithJsonContentTypeIsMalformed() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        assertMalformedBody(patchWithContentType(id, MediaType.APPLICATION_JSON, ""), id);
    }

    @Test
    void F3_AC_9_truncatedJsonIsMalformed() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        assertMalformedBody(patchRaw(String.valueOf(id), "{\"status\":"), id);
    }

    @Test
    void F3_AC_9_nullLiteralIsMalformed() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        assertMalformedBody(patchRaw(String.valueOf(id), "null"), id);
    }

    @Test
    void F3_AC_9_emptyArrayIsMalformed() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        assertMalformedBody(patchRaw(String.valueOf(id), "[]"), id);
    }

    @Test
    void F3_AC_9_topLevelStringIsMalformed() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        assertMalformedBody(patchRaw(String.valueOf(id), "\"x\""), id);
    }

    @Test
    void F3_AC_9_topLevelNumberIsMalformed() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        assertMalformedBody(patchRaw(String.valueOf(id), "5"), id);
    }

    // ---------------------------------------------------------------- AC: job id and order

    @Test
    void F3_AC_10_nonNumericDecimalAndHugeJobIdsNameJobId() throws Exception {
        checkBadJobIds();
    }

    @Test
    void F3_AC_12_invalidBodyBeatsUnknownJob() throws Exception {
        int jobsBefore = totalJobs();
        MvcResult r = patchRaw("9999", "{\"status\": \"DONE\"}");
        assertBadRequestNaming(r, "status", "DONE");
        assertEquals(jobsBefore, totalJobs(), "number of jobs");
    }

    @Test
    void F3_AC_25_scheduledTargetForCompletedJobIsBadRequestNotConflict() throws Exception {
        long id = newJob(JobStatus.COMPLETED);
        MvcResult r = patchRaw(String.valueOf(id), "{\"status\": \"SCHEDULED\"}");
        assertBadRequestNaming(r, "status", null);
        assertEquals("COMPLETED", statusOf(TECH, id));
    }

    @Test
    void F3_AC_28_zeroAndNegativeJobIdsAreNotFound() throws Exception {
        checkJobIdsWithNoJob();
    }

    // ---------------------------------------------------------------- EC

    @Test
    void F3_EC_1_zeroOrNegativeJobIdWithNoJobIsNotFound() throws Exception {
        checkJobIdsWithNoJob();
    }

    @Test
    void F3_EC_2_badJobIdsAreBadRequestNamingJobId() throws Exception {
        checkBadJobIds();
    }

    @Test
    void F3_EC_3_everyUnreadableOrNonObjectBodyGivesSharedMalformedMessage() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        assertMalformed(mockMvc.perform(patch("/api/jobs/" + id + "/status")).andReturn());
        assertMalformed(mockMvc.perform(patch("/api/jobs/" + id + "/status").content("")).andReturn());
        for (String json : new String[]{"", "{\"status\":", "null", "[]", "\"x\"", "5"}) {
            assertMalformed(patchRaw(String.valueOf(id), json));
        }
        assertEquals("SCHEDULED", statusOf(TECH, id));
    }

    @Test
    void F3_EC_4_everyBadStatusValueNamesStatus() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        for (String json : new String[]{"{}", "{\"status\": null}", "{\"status\": \"\"}", "{\"status\": 5}",
                "{\"status\": true}", "{\"status\": \"DONE\"}", "{\"status\": \"completed\"}"}) {
            assertBadRequestNaming(patchRaw(String.valueOf(id), json), "status", null);
        }
        assertEquals("SCHEDULED", statusOf(TECH, id));
    }

    @Test
    void F3_EC_5_scheduledTargetForScheduledJobIsBadRequest() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        MvcResult r = patchRaw(String.valueOf(id), "{\"status\": \"SCHEDULED\"}");
        assertBadRequestNaming(r, "status", null);
        assertEquals("SCHEDULED", statusOf(TECH, id));
    }

    @Test
    void F3_EC_6_scheduledTargetForClosedJobIsBadRequestNotConflict() throws Exception {
        long completed = newJob(JobStatus.COMPLETED);
        long cancelled = newJob(JobStatus.CANCELLED);
        assertBadRequestNaming(patchRaw(String.valueOf(completed), "{\"status\": \"SCHEDULED\"}"), "status", null);
        assertBadRequestNaming(patchRaw(String.valueOf(cancelled), "{\"status\": \"SCHEDULED\"}"), "status", null);
        assertEquals("COMPLETED", statusOf(TECH, completed));
        assertEquals("CANCELLED", statusOf(TECH, cancelled));
    }

    @Test
    void F3_EC_10_extraFieldsAreIgnored() throws Exception {
        checkExtraFieldIsIgnored();
    }

    @Test
    void F3_EC_14_jobWhoseEndTimeHasPassedCanBeCancelled() throws Exception {
        long id = newJob(TECH, LocalDateTime.of(2020, 2, 3, 9, 0), LocalDateTime.of(2020, 2, 3, 10, 0),
                JobStatus.SCHEDULED);
        MvcResult r = patchStatus(id, "CANCELLED");
        assertEquals(200, code(r), "status; body: " + r.getResponse().getContentAsString());
        assertEquals("CANCELLED", body(r).path("status").asString());
        assertEquals("CANCELLED", statusOf(TECH, id));
    }

    // ---------------------------------------------------------------- NFR-1

    @Test
    void F3_NFR_1_everyKindOfRejectionCarriesAMessageWithNoInternals() throws Exception {
        long scheduled = newJob(JobStatus.SCHEDULED);
        long completed = newJob(JobStatus.COMPLETED);
        // 400 job id
        assertApiError(patchRaw("abc", "{\"status\": \"COMPLETED\"}"), 400);
        // 400 body (unreadable) and 400 status value
        assertApiError(patchRaw(String.valueOf(scheduled), "{\"status\":"), 400);
        assertApiError(patchRaw(String.valueOf(scheduled), "[]"), 400);
        assertApiError(patchRaw(String.valueOf(scheduled), "{\"status\": \"DONE\"}"), 400);
        assertApiError(patchRaw(String.valueOf(scheduled), "{\"status\": {\"a\": 1}}"), 400);
        // 404
        assertApiError(patchRaw("9999", "{\"status\": \"COMPLETED\"}"), 404);
        // 409
        assertApiError(patchRaw(String.valueOf(completed), "{\"status\": \"CANCELLED\"}"), 409);
        assertEquals("SCHEDULED", statusOf(TECH, scheduled));
        assertEquals("COMPLETED", statusOf(TECH, completed));
    }

    // ---------------------------------------------------------------- ADR-017 Confirmation extras

    @Test
    void ADR017_AC_22_numbersOneAndZeroNameStatus() throws Exception {
        // 1 and 0 are in range for an enum field: a typed enum field would accept them (Option B).
        assertBadStatusBody("{\"status\": 1}", null);
        assertBadStatusBody("{\"status\": 0}", null);
    }

    @Test
    void ADR017_EC_4_arrayStatusValueNamesStatus() throws Exception {
        assertBadStatusBody("{\"status\": [\"COMPLETED\"]}", null);
        assertBadStatusBody("{\"status\": []}", null);
    }

    @Test
    void ADR017_EC_4_objectStatusValueNamesStatus() throws Exception {
        assertBadStatusBody("{\"status\": {\"value\": \"COMPLETED\"}}", null);
        assertBadStatusBody("{\"status\": {}}", null);
    }

    @Test
    void ADR017_AC_29_extraFieldIsIgnored() throws Exception {
        checkExtraFieldIsIgnored();
    }

    @Test
    void ADR017_AC_10_threeBadJobIdsNameJobId() throws Exception {
        checkBadJobIds();
    }

    @Test
    void ADR017_AC_12_AC_25_invalidBodyIsCheckedBeforeJobState() throws Exception {
        checkInvalidBodyBeatsJobState();
    }

    @Test
    void ADR017_AC_9_everyUnreadableBodyGivesSharedMessageWithNoFieldNamed() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        for (String json : new String[]{"{\"status\":", "null", "[]", "\"x\"", "5"}) {
            String message = assertApiError(patchRaw(String.valueOf(id), json), 400);
            assertEquals(MALFORMED, message);
            assertFalse(message.contains("status"), "no field is named: " + message);
        }
    }

    @Test
    void ADR017_NFR_1_messagesCarryNoClassOrPackageName() throws Exception {
        long id = newJob(JobStatus.SCHEDULED);
        for (String json : new String[]{"{\"status\": 5}", "{\"status\": [1]}", "{\"status\": {\"a\":1}}",
                "{\"status\":", "[]"}) {
            assertNoInternals(message(patchRaw(String.valueOf(id), json)));
        }
    }
}
