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

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.TreeSet;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;

/**
 * Feature 4 independent HTTP tests, part 1 (deadline, breach rule, clock control, field list).
 * Written from spec v3.0, ADR-018 and plan section 2 only. Full Spring context, MockMvc, JSON and a
 * test-owned mutable clock. Every test method uses its own day (a different year) and spreads over
 * the three seeded technicians, because the cached context is shared and overlapping bookings
 * return 409. Times are set relative to the job's own startTime (deadline D = startTime + 4 hours).
 */
@SpringBootTest
@AutoConfigureMockMvc
@Import(F4SlaTestClockSetup.class)
class F4SlaPart1HttpTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private F4SlaTestClockSetup.F4SlaMutableClock clock;

    private final ObjectMapper mapper = new ObjectMapper();

    @BeforeEach
    void resetClock() {
        clock.setNow(LocalDateTime.of(2000, 1, 1, 0, 0, 0));
    }

    // ------------------------------------------------------------------ helpers

    /** Start of the job for slot k: 09:00 on 15 June of year 2060 + k. Each test uses its own k. */
    private static LocalDateTime slot(int k) {
        return LocalDate.of(2060 + k, 6, 15).atTime(9, 0);
    }

    private static long tech(int k) {
        return 1 + (k % 3);
    }

    private JsonNode book(long technicianId, LocalDateTime start, LocalDateTime end) throws Exception {
        return book(technicianId, start, end, "");
    }

    private JsonNode book(long technicianId, LocalDateTime start, LocalDateTime end, String extraJson) throws Exception {
        String body = "{\"technicianId\":" + technicianId
                + ",\"customerName\":\"F4 customer\""
                + ",\"startTime\":\"" + start + "\""
                + ",\"endTime\":\"" + end + "\"" + extraJson + "}";
        String content = mockMvc.perform(post("/api/jobs").contentType(MediaType.APPLICATION_JSON).content(body))
                .andReturn().getResponse().getContentAsString();
        JsonNode node = mapper.readTree(content);
        assertTrue(node.has("id"), "booking did not return a job: " + content);
        return node;
    }

    private JsonNode bookOneHour(int k) throws Exception {
        LocalDateTime start = slot(k);
        return book(tech(k), start, start.plusHours(1));
    }

    private JsonNode patchStatus(long jobId, String status) throws Exception {
        var result = mockMvc.perform(patch("/api/jobs/" + jobId + "/status")
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"status\":\"" + status + "\"}")).andReturn().getResponse();
        assertEquals(200, result.getStatus(), "PATCH failed: " + result.getContentAsString());
        return mapper.readTree(result.getContentAsString());
    }

    private JsonNode entry(long technicianId, long jobId) throws Exception {
        String content = mockMvc.perform(get("/api/technicians/" + technicianId + "/jobs"))
                .andReturn().getResponse().getContentAsString();
        for (JsonNode n : mapper.readTree(content)) {
            if (n.path("id").asLong() == jobId) {
                return n;
            }
        }
        throw new AssertionError("job " + jobId + " not in the list of technician " + technicianId);
    }

    private static LocalDateTime deadlineOf(LocalDateTime start) {
        return start.plusHours(4);
    }

    private static void assertSla(JsonNode node, LocalDateTime expectedDeadline, boolean expectedBreached) {
        assertTrue(node.path("slaDeadline").isTextual(), "slaDeadline must be a JSON string");
        assertEquals(expectedDeadline, LocalDateTime.parse(node.get("slaDeadline").asText()));
        assertTrue(node.path("slaBreached").isBoolean(), "slaBreached must be a JSON boolean");
        assertEquals(expectedBreached, node.get("slaBreached").asBoolean());
    }

    private static List<String> fieldNames(JsonNode node) {
        List<String> names = new ArrayList<>();
        node.fieldNames().forEachRemaining(names::add);
        return names;
    }

    private static void assertSixFields(JsonNode node, Long expectedId, long technicianId, String customer,
                                        LocalDateTime start, LocalDateTime end, String status) {
        assertTrue(node.has("id") && node.get("id").isIntegralNumber(), "id must be a JSON number");
        if (expectedId != null) {
            assertEquals(expectedId.longValue(), node.get("id").asLong());
        }
        assertTrue(node.has("technicianId") && node.get("technicianId").isIntegralNumber(),
                "technicianId must be a JSON number");
        assertEquals(technicianId, node.get("technicianId").asLong());
        assertTrue(node.has("customerName") && node.get("customerName").isTextual(),
                "customerName must be a JSON string");
        assertEquals(customer, node.get("customerName").asText());
        assertTrue(node.has("startTime") && node.get("startTime").isTextual(), "startTime must be a JSON string");
        assertEquals(start, LocalDateTime.parse(node.get("startTime").asText()));
        assertTrue(node.has("endTime") && node.get("endTime").isTextual(), "endTime must be a JSON string");
        assertEquals(end, LocalDateTime.parse(node.get("endTime").asText()));
        assertTrue(node.has("status") && node.get("status").isTextual(), "status must be a JSON string");
        assertEquals(status, node.get("status").asText());
        assertEquals(new TreeSet<>(List.of("id", "technicianId", "customerName", "startTime", "endTime",
                        "status", "slaDeadline", "slaBreached")),
                new TreeSet<>(fieldNames(node)), "only slaDeadline and slaBreached may be added");
        assertEquals(node.get("startTime").asText().length(), node.get("slaDeadline").asText().length(),
                "slaDeadline must have the format of startTime");
        assertTrue(node.get("slaDeadline").isTextual());
        assertTrue(node.get("slaBreached").isBoolean());
    }

    // ------------------------------------------------------------------ AC-1, EC-7, EC-8

    @Test
    void F4_AC_1_deadlineIsStartTimePlusFourHoursOnPostAndList() throws Exception {
        LocalDateTime start = slot(0);
        clock.setNow(start);
        JsonNode posted = book(tech(0), start, start.plusHours(1));
        assertEquals(LocalDateTime.of(start.toLocalDate(), java.time.LocalTime.of(13, 0)),
                LocalDateTime.parse(posted.get("slaDeadline").asText()));
        JsonNode listed = entry(tech(0), posted.get("id").asLong());
        assertEquals(LocalDateTime.of(start.toLocalDate(), java.time.LocalTime.of(13, 0)),
                LocalDateTime.parse(listed.get("slaDeadline").asText()));
    }

    @Test
    void F4_AC_1_deadlineIsStartTimePlusFourHoursOnPatch() throws Exception {
        LocalDateTime start = slot(1);
        clock.setNow(start);
        JsonNode posted = book(tech(1), start, start.plusHours(1));
        JsonNode patched = patchStatus(posted.get("id").asLong(), "COMPLETED");
        assertEquals(deadlineOf(start), LocalDateTime.parse(patched.get("slaDeadline").asText()));
    }

    @Test
    void F4_EC_7_deadlineCrossingMidnightAndYearEnd() throws Exception {
        LocalDateTime start = LocalDateTime.of(2062, 12, 31, 22, 0, 0);
        clock.setNow(start);
        JsonNode posted = book(tech(2), start, start.plusMinutes(30));
        LocalDateTime expected = LocalDateTime.of(2063, 1, 1, 2, 0, 0);
        assertEquals(expected, LocalDateTime.parse(posted.get("slaDeadline").asText()));
        assertEquals(expected, LocalDateTime.parse(entry(tech(2), posted.get("id").asLong())
                .get("slaDeadline").asText()));
    }

    @Test
    void F4_EC_8_longJobDeadlineStillStartPlusFourHoursNotEndTime() throws Exception {
        LocalDateTime start = slot(3);
        clock.setNow(start);
        LocalDateTime end = start.plusHours(11);
        JsonNode posted = book(tech(3), start, end);
        assertEquals(deadlineOf(start), LocalDateTime.parse(posted.get("slaDeadline").asText()));
        JsonNode listed = entry(tech(3), posted.get("id").asLong());
        assertEquals(deadlineOf(start), LocalDateTime.parse(listed.get("slaDeadline").asText()));
        assertEquals(end, LocalDateTime.parse(listed.get("endTime").asText()));
    }

    // ------------------------------------------------------------------ AC-2 to AC-4, EC-1 to EC-3

    private void scheduledAt(int k, long secondsFromDeadline, boolean expectedBreached) throws Exception {
        LocalDateTime start = slot(k);
        JsonNode posted = book(tech(k), start, start.plusHours(1));
        clock.setNow(deadlineOf(start).plusSeconds(secondsFromDeadline));
        long id = posted.get("id").asLong();
        assertSla(entry(tech(k), id), deadlineOf(start), expectedBreached);
    }

    @Test
    void F4_AC_2_scheduledOneSecondAfterDeadlineIsBreached() throws Exception {
        scheduledAt(4, 1, true);
    }

    @Test
    void F4_AC_3_scheduledOneSecondBeforeDeadlineIsNotBreached() throws Exception {
        scheduledAt(5, -1, false);
    }

    @Test
    void F4_AC_4_scheduledExactlyAtDeadlineIsNotBreached() throws Exception {
        scheduledAt(6, 0, false);
    }

    @Test
    void F4_EC_1_currentTimeEqualToDeadlineIsNotBreached() throws Exception {
        scheduledAt(7, 0, false);
    }

    @Test
    void F4_EC_2_currentTimeOneSecondAfterDeadlineIsBreached() throws Exception {
        scheduledAt(8, 1, true);
    }

    @Test
    void F4_EC_3_futureStartTimeHasFutureDeadlineAndIsNotBreached() throws Exception {
        LocalDateTime start = slot(9);
        JsonNode posted = book(tech(9), start, start.plusHours(1));
        clock.setNow(start.minusDays(1));
        JsonNode listed = entry(tech(9), posted.get("id").asLong());
        assertSla(listed, deadlineOf(start), false);
        assertTrue(LocalDateTime.parse(listed.get("slaDeadline").asText()).isAfter(start.minusDays(1)));
    }

    // ------------------------------------------------------------------ AC-5, AC-6, EC-4, EC-5

    private void closedFarPastDeadline(int k, String target) throws Exception {
        LocalDateTime start = slot(k);
        JsonNode posted = book(tech(k), start, start.plusHours(1));
        long id = posted.get("id").asLong();
        clock.setNow(deadlineOf(start).plusDays(30));
        JsonNode patched = patchStatus(id, target);
        assertEquals(target, patched.get("status").asText());
        assertSla(patched, deadlineOf(start), false);
        JsonNode listed = entry(tech(k), id);
        assertEquals(target, listed.get("status").asText());
        assertSla(listed, deadlineOf(start), false);
    }

    @Test
    void F4_AC_5_completedJobThirtyDaysPastDeadlineIsNotBreached() throws Exception {
        closedFarPastDeadline(10, "COMPLETED");
    }

    @Test
    void F4_AC_6_cancelledJobThirtyDaysPastDeadlineIsNotBreached() throws Exception {
        closedFarPastDeadline(11, "CANCELLED");
    }

    @Test
    void F4_EC_4_completedJobFarPastDeadlineIsNotBreached() throws Exception {
        closedFarPastDeadline(12, "COMPLETED");
    }

    @Test
    void F4_EC_5_cancelledJobFarPastDeadlineIsNotBreached() throws Exception {
        closedFarPastDeadline(13, "CANCELLED");
    }

    // ------------------------------------------------------------------ AC-10, AC-15, NFR-3

    @Test
    void F4_AC_10_settingTheClockTwiceChangesTheFlagWithNoWaitAndNoStatusChange() throws Exception {
        LocalDateTime start = slot(14);
        JsonNode posted = book(tech(14), start, start.plusHours(1));
        long id = posted.get("id").asLong();
        LocalDateTime d = deadlineOf(start);
        clock.setNow(d.minusHours(1));
        assertSla(entry(tech(14), id), d, false);
        clock.setNow(d.plusSeconds(1));
        JsonNode second = entry(tech(14), id);
        assertSla(second, d, true);
        assertEquals("SCHEDULED", second.get("status").asText());
    }

    @Test
    void F4_AC_15_sameJobReadTwiceAtOneFixedTimeGivesSameValues() throws Exception {
        LocalDateTime start = slot(15);
        JsonNode posted = book(tech(15), start, start.plusHours(1));
        long id = posted.get("id").asLong();
        clock.setNow(deadlineOf(start).plusSeconds(1));
        JsonNode first = entry(tech(15), id);
        JsonNode second = entry(tech(15), id);
        assertEquals(first.get("slaDeadline"), second.get("slaDeadline"));
        assertEquals(first.get("slaBreached"), second.get("slaBreached"));
        assertTrue(second.get("slaBreached").asBoolean());
    }

    @Test
    void F4_NFR_3_wholeEntryIsIdenticalAcrossReadsAndPostAndPatchBodiesMatchTheList() throws Exception {
        LocalDateTime start = slot(16);
        clock.setNow(deadlineOf(start).plusSeconds(1));
        long t = tech(16);
        JsonNode posted = book(t, start, start.plusHours(1));
        long id = posted.get("id").asLong();

        // (1) status and clock fixed: the whole entry is identical across two reads.
        JsonNode read1 = entry(t, id);
        JsonNode read2 = entry(t, id);
        assertEquals(read1, read2);

        // (2a) the POST 201 body carries the same SLA values as the list entry.
        assertEquals(posted.get("slaDeadline"), read1.get("slaDeadline"));
        assertEquals(posted.get("slaBreached"), read1.get("slaBreached"));

        // (2b) a job just closed by PATCH: PATCH body equals the later list entry (no second PATCH).
        LocalDateTime start2 = slot(17);
        long t2 = tech(17);
        clock.setNow(deadlineOf(start2).plusSeconds(1));
        JsonNode posted2 = book(t2, start2, start2.plusHours(1));
        long id2 = posted2.get("id").asLong();
        JsonNode patched = patchStatus(id2, "COMPLETED");
        JsonNode after = entry(t2, id2);
        assertEquals(patched.get("slaDeadline"), after.get("slaDeadline"));
        assertEquals(patched.get("slaBreached"), after.get("slaBreached"));
        assertEquals(after, entry(t2, id2));
    }

    // ------------------------------------------------------------------ AC-11 and NFR-1

    @Test
    void F4_AC_11_postBodyKeepsSixFieldsWithNameTypeAndValue() throws Exception {
        LocalDateTime start = slot(18);
        LocalDateTime end = start.plusHours(2);
        clock.setNow(start);
        JsonNode posted = book(tech(18), start, end);
        assertSixFields(posted, null, tech(18), "F4 customer", start, end, "SCHEDULED");
        assertNotNull(posted.get("id"));
    }

    @Test
    void F4_AC_11_patchBodyKeepsSixFieldsWithNameTypeAndValue() throws Exception {
        LocalDateTime startA = slot(19);
        LocalDateTime endA = startA.plusHours(2);
        LocalDateTime startB = slot(20);
        LocalDateTime endB = startB.plusHours(3);
        clock.setNow(startA);
        JsonNode postedA = book(tech(19), startA, endA);
        JsonNode postedB = book(tech(20), startB, endB);
        long idA = postedA.get("id").asLong();
        long idB = postedB.get("id").asLong();

        JsonNode completed = patchStatus(idA, "COMPLETED");
        assertSixFields(completed, idA, tech(19), "F4 customer", startA, endA, "COMPLETED");

        JsonNode cancelled = patchStatus(idB, "CANCELLED");
        assertSixFields(cancelled, idB, tech(20), "F4 customer", startB, endB, "CANCELLED");
    }

    @Test
    void F4_AC_11_listEntryKeepsSixFieldsWithNameTypeAndValueBeforeAndAfterPatch() throws Exception {
        LocalDateTime start = slot(21);
        LocalDateTime end = start.plusHours(2);
        clock.setNow(start);
        long t = tech(21);
        JsonNode posted = book(t, start, end);
        long id = posted.get("id").asLong();

        assertSixFields(entry(t, id), id, t, "F4 customer", start, end, "SCHEDULED");

        patchStatus(id, "COMPLETED");
        assertSixFields(entry(t, id), id, t, "F4 customer", start, end, "COMPLETED");
    }

    @Test
    void F4_NFR_1_exactlyTwoFieldsAreAddedToTheJobJsonOnAllThreeEndpoints() throws Exception {
        LocalDateTime start = slot(22);
        long t = tech(22);
        clock.setNow(start);
        JsonNode posted = book(t, start, start.plusHours(1));
        long id = posted.get("id").asLong();
        assertEquals(8, posted.size());
        assertEquals(8, entry(t, id).size());
        assertEquals(8, patchStatus(id, "CANCELLED").size());
        for (String name : List.of("id", "technicianId", "customerName", "startTime", "endTime", "status")) {
            assertTrue(posted.has(name), "missing " + name);
        }
        assertTrue(posted.has("slaDeadline"));
        assertTrue(posted.has("slaBreached"));
    }

    // ------------------------------------------------------------------ AC-13, EC-11

    @Test
    void F4_AC_13_clientSentSlaValuesInBookingBodyAreReplacedByDerivedValues() throws Exception {
        LocalDateTime start = slot(23);
        LocalDateTime d = deadlineOf(start);
        clock.setNow(d.minusHours(1));
        JsonNode posted = book(tech(23), start, start.plusHours(1),
                ",\"slaDeadline\":\"1999-01-01T00:00:00\",\"slaBreached\":true");
        assertSla(posted, d, false);
        assertSla(entry(tech(23), posted.get("id").asLong()), d, false);
    }

    @Test
    void F4_EC_11_clientSentSlaValuesAreIgnoredNotRejected() throws Exception {
        LocalDateTime start = slot(24);
        LocalDateTime d = deadlineOf(start);
        clock.setNow(d.plusSeconds(1));
        String body = "{\"technicianId\":" + tech(24)
                + ",\"customerName\":\"F4 customer\""
                + ",\"startTime\":\"" + start + "\""
                + ",\"endTime\":\"" + start.plusHours(1) + "\""
                + ",\"slaDeadline\":\"1999-01-01T00:00:00\",\"slaBreached\":false}";
        var response = mockMvc.perform(post("/api/jobs").contentType(MediaType.APPLICATION_JSON).content(body))
                .andReturn().getResponse();
        assertEquals(201, response.getStatus());
        JsonNode posted = mapper.readTree(response.getContentAsString());
        assertSla(posted, d, true);
        assertFalse(posted.get("slaDeadline").asText().startsWith("1999"));
    }
}
