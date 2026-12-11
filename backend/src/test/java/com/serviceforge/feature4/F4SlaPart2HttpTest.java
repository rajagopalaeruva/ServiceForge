package com.serviceforge.feature4;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;

import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;

/**
 * Feature 4, independent HTTP tests part 2: status change (AC-7, EC-6), all three endpoints (AC-8),
 * seeded jobs (AC-9) and unchanged rejections (EC-9). Written from the spec, ADR-018 and the plan only.
 *
 * Each test uses its own day (years 2040 to 2049) so bookings never overlap in the shared context.
 * Times are set relative to the job's own startTime; deadline D = startTime + 4 hours.
 */
@SpringBootTest
@AutoConfigureMockMvc
@Import(F4SlaPart2TestClock.class)
class F4SlaPart2HttpTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private F4SlaPart2TestClock.Mutable clock;

    private final ObjectMapper mapper = new ObjectMapper();

    @BeforeEach
    void resetClock() {
        clock.set(LocalDateTime.of(2039, 1, 1, 0, 0));
    }

    // ------------------------------------------------------------------ helpers

    private static String bookingBody(long technicianId, LocalDateTime start) {
        return "{\"technicianId\":" + technicianId + ",\"customerName\":\"F4 part2 customer\","
                + "\"startTime\":\"" + start + "\",\"endTime\":\"" + start.plusHours(1) + "\"}";
    }

    private MvcResult book(long technicianId, LocalDateTime start) throws Exception {
        return mockMvc.perform(post("/api/jobs").contentType(MediaType.APPLICATION_JSON)
                .content(bookingBody(technicianId, start))).andReturn();
    }

    private JsonNode json(MvcResult r) throws Exception {
        return mapper.readTree(r.getResponse().getContentAsString());
    }

    private MvcResult patchStatus(long jobId, String target) throws Exception {
        return mockMvc.perform(patch("/api/jobs/" + jobId + "/status")
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"status\":\"" + target + "\"}")).andReturn();
    }

    private JsonNode listing(long technicianId) throws Exception {
        MvcResult r = mockMvc.perform(get("/api/technicians/" + technicianId + "/jobs")).andReturn();
        assertEquals(200, r.getResponse().getStatus(), "listing status");
        return json(r);
    }

    private JsonNode listEntry(long technicianId, long jobId) throws Exception {
        for (JsonNode n : listing(technicianId)) {
            if (n.path("id").asLong() == jobId) {
                return n;
            }
        }
        throw new AssertionError("job " + jobId + " not in listing of technician " + technicianId);
    }

    private static LocalDateTime deadline(LocalDateTime start) {
        return start.plusHours(4);
    }

    private static void assertSla(JsonNode job, LocalDateTime start, boolean breached, String where) {
        assertTrue(job.hasNonNull("slaDeadline"), where + ": slaDeadline missing");
        assertEquals(deadline(start), LocalDateTime.parse(job.get("slaDeadline").asText()),
                where + ": slaDeadline");
        assertTrue(job.has("slaBreached") && job.get("slaBreached").isBoolean(),
                where + ": slaBreached must be a boolean");
        assertEquals(breached, job.get("slaBreached").asBoolean(), where + ": slaBreached");
    }

    private static void assertNoSlaFields(JsonNode body, String where) {
        assertFalse(body.has("slaDeadline"), where + ": must not carry slaDeadline");
        assertFalse(body.has("slaBreached"), where + ": must not carry slaBreached");
    }

    // ------------------------------------------------------------------ AC-7

    @Test
    void F4_AC_7_completingABreachedJobClearsTheFlagOnPatchAndOnLaterRead() throws Exception {
        long tech = 1L;
        LocalDateTime start = LocalDateTime.of(2040, 3, 5, 10, 0);
        clock.set(deadline(start).plusSeconds(1));

        MvcResult created = book(tech, start);
        assertEquals(201, created.getResponse().getStatus());
        long jobId = json(created).get("id").asLong();
        assertSla(json(created), start, true, "POST precondition");
        assertSla(listEntry(tech, jobId), start, true, "list precondition");

        MvcResult patched = patchStatus(jobId, "COMPLETED");
        assertEquals(200, patched.getResponse().getStatus());
        JsonNode patchedBody = json(patched);
        assertEquals("COMPLETED", patchedBody.get("status").asText());
        assertSla(patchedBody, start, false, "PATCH 200");

        JsonNode later = listEntry(tech, jobId);
        assertEquals("COMPLETED", later.get("status").asText());
        assertSla(later, start, false, "later list read");
    }

    // ------------------------------------------------------------------ EC-6

    @Test
    void F4_EC_6_cancellingABreachedJobClearsTheFlagOnPatchAndOnLaterRead() throws Exception {
        long tech = 2L;
        LocalDateTime start = LocalDateTime.of(2041, 4, 9, 10, 0);
        clock.set(deadline(start).plusSeconds(1));

        MvcResult created = book(tech, start);
        assertEquals(201, created.getResponse().getStatus());
        long jobId = json(created).get("id").asLong();
        assertSla(json(created), start, true, "POST precondition");

        MvcResult patched = patchStatus(jobId, "CANCELLED");
        assertEquals(200, patched.getResponse().getStatus());
        JsonNode patchedBody = json(patched);
        assertEquals("CANCELLED", patchedBody.get("status").asText());
        assertSla(patchedBody, start, false, "PATCH 200");

        JsonNode later = listEntry(tech, jobId);
        assertEquals("CANCELLED", later.get("status").asText());
        assertSla(later, start, false, "later list read");
    }

    // ------------------------------------------------------------------ AC-8

    @Test
    void F4_AC_8_postBodyCarriesDeadlineAndBreachedTrueWhenClockIsPastDeadline() throws Exception {
        LocalDateTime start = LocalDateTime.of(2042, 5, 14, 9, 0);
        clock.set(deadline(start).plusSeconds(1));

        MvcResult created = book(3L, start);
        assertEquals(201, created.getResponse().getStatus());
        JsonNode body = json(created);
        assertEquals(start, LocalDateTime.parse(body.get("startTime").asText()));
        assertSla(body, start, true, "POST 201");
    }

    @Test
    void F4_AC_8_postBodyCarriesDeadlineAndBreachedFalseWhenClockIsBeforeDeadline() throws Exception {
        LocalDateTime start = LocalDateTime.of(2043, 6, 18, 9, 0);
        clock.set(deadline(start).minusSeconds(1));

        MvcResult created = book(1L, start);
        assertEquals(201, created.getResponse().getStatus());
        assertSla(json(created), start, false, "POST 201");
    }

    @Test
    void F4_AC_8_allThreeEndpointsCarryBothValues() throws Exception {
        long tech = 2L;
        LocalDateTime start = LocalDateTime.of(2044, 7, 22, 9, 0);
        clock.set(deadline(start).plusSeconds(1));

        MvcResult created = book(tech, start);
        assertEquals(201, created.getResponse().getStatus());
        long jobId = json(created).get("id").asLong();
        assertSla(json(created), start, true, "POST 201");
        assertSla(listEntry(tech, jobId), start, true, "GET listing");

        MvcResult patched = patchStatus(jobId, "CANCELLED");
        assertEquals(200, patched.getResponse().getStatus());
        assertSla(json(patched), start, false, "PATCH 200");
        assertSla(listEntry(tech, jobId), start, false, "GET listing after PATCH");
    }

    // ------------------------------------------------------------------ AC-9

    @Test
    void F4_AC_9_everySeededJobHasNonNullDeadlineAndBooleanFlag() throws Exception {
        int seen = 0;
        for (long tech = 1; tech <= 3; tech++) {
            for (JsonNode job : listing(tech)) {
                seen++;
                assertTrue(job.hasNonNull("slaDeadline"), "technician " + tech + " job "
                        + job.path("id") + ": slaDeadline must be non-null");
                assertTrue(job.get("slaDeadline").isTextual(), "slaDeadline must be a string");
                LocalDateTime.parse(job.get("slaDeadline").asText());
                assertTrue(job.has("slaBreached") && job.get("slaBreached").isBoolean(),
                        "technician " + tech + " job " + job.path("id") + ": slaBreached must be a boolean");
            }
        }
        assertTrue(seen > 0, "expected at least one seeded job in the listings");
    }

    // ------------------------------------------------------------------ EC-9

    @Test
    void F4_EC_9_unknownJobKeepsNotFoundApiErrorWithNoSlaFields() throws Exception {
        MvcResult r = patchStatus(987654321L, "COMPLETED");
        assertEquals(404, r.getResponse().getStatus());
        JsonNode body = json(r);
        assertEquals("Job 987654321 not found", body.path("message").asText());
        assertNoSlaFields(body, "404");
    }

    @Test
    void F4_EC_9_invalidStatusKeepsBadRequestApiErrorWithNoSlaFields() throws Exception {
        MvcResult r = patchStatus(1L, "DONE");
        assertEquals(400, r.getResponse().getStatus());
        JsonNode body = json(r);
        assertEquals("status must be COMPLETED or CANCELLED", body.path("message").asText());
        assertNoSlaFields(body, "400 invalid status");
    }

    @Test
    void F4_EC_9_malformedBodyKeepsBadRequestApiErrorWithNoSlaFields() throws Exception {
        MvcResult r = mockMvc.perform(patch("/api/jobs/1/status")
                .contentType(MediaType.APPLICATION_JSON).content("{not json")).andReturn();
        assertEquals(400, r.getResponse().getStatus());
        JsonNode body = json(r);
        assertEquals("Malformed request body", body.path("message").asText());
        assertNoSlaFields(body, "400 malformed");

        MvcResult bookingMalformed = mockMvc.perform(post("/api/jobs")
                .contentType(MediaType.APPLICATION_JSON).content("{not json")).andReturn();
        assertEquals(400, bookingMalformed.getResponse().getStatus());
        assertEquals("Malformed request body", json(bookingMalformed).path("message").asText());
        assertNoSlaFields(json(bookingMalformed), "400 malformed booking");
    }

    @Test
    void F4_EC_9_overlappingBookingKeepsConflictApiErrorWithNoSlaFields() throws Exception {
        LocalDateTime start = LocalDateTime.of(2045, 8, 11, 9, 0);
        MvcResult first = book(3L, start);
        assertEquals(201, first.getResponse().getStatus());

        MvcResult second = book(3L, start.plusMinutes(30));
        assertEquals(409, second.getResponse().getStatus());
        JsonNode body = json(second);
        assertTrue(body.hasNonNull("message") && !body.get("message").asText().isBlank(),
                "409 must carry an ApiError message");
        assertNoSlaFields(body, "409");
    }

    @Test
    void F4_EC_9_unknownTechnicianBookingKeepsNotFoundApiErrorWithNoSlaFields() throws Exception {
        LocalDateTime start = LocalDateTime.of(2046, 9, 3, 9, 0);
        MvcResult r = book(999999L, start);
        assertEquals(404, r.getResponse().getStatus());
        JsonNode body = json(r);
        assertTrue(body.hasNonNull("message") && !body.get("message").asText().isBlank(),
                "404 must carry an ApiError message");
        assertNoSlaFields(body, "404 booking");
    }
}
