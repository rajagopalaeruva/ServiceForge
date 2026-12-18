package com.serviceforge.controller;

import com.serviceforge.testsupport.Feature4Clock;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.test.web.servlet.MvcResult;
import tools.jackson.databind.JsonNode;

import java.time.LocalDateTime;
import java.util.LinkedHashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * T-t2: HTTP tests for booking (priority, errors, order, response fields). Written from spec 1.1,
 * ADR-026 and ADR-027. MockMvc, no port; one @Primary Feature4Clock.
 */
@SpringBootTest(properties = "serviceforge.test.suite=f4-t2")
@AutoConfigureMockMvc
@Import(Feature4Clock.Config.class)
class Feature4BookingHttpTest extends Feature4HttpSupport {

    @BeforeEach
    void resetClock() {
        clock().set(T0);
    }

    /** The eight AC-3 values as raw JSON, with a plain-text form of what was sent. */
    private static Map<String, String> invalidPriorities() {
        Map<String, String> m = new LinkedHashMap<>();
        m.put("\"P4\"", "P4");
        m.put("\"p1\"", "p1");
        m.put("\" P1\"", " P1");
        m.put("\"\"", "");
        m.put("null", "null");
        m.put("1", "1");
        m.put("[\"P1\"]", "[");
        m.put("{}", "{}");
        return m;
    }

    @Test
    void F4_AC_1_BookingWithEachPriorityReturns201AndThePriority() throws Exception {
        for (String p : new String[]{"P1", "P2", "P3"}) {
            MvcResult r = book("\"" + p + "\"", T0);
            assertEquals(201, code(r), r.getResponse().getContentAsString());
            assertEquals(p, body(r).path("priority").asString());
        }
    }

    @Test
    void F4_AC_2_BookingWithoutPriorityDefaultsToP3() throws Exception {
        MvcResult r = book(null, T0);
        assertEquals(201, code(r));
        assertEquals("P3", body(r).path("priority").asString());
    }

    @Test
    void F4_AC_3_EachInvalidPriorityGives400ExactMessageAndNoJob() throws Exception {
        for (Map.Entry<String, String> e : invalidPriorities().entrySet()) {
            int before = listing(TECH).size();
            MvcResult r = book(e.getKey(), T0);
            assertEquals(400, code(r), "priority " + e.getKey() + ": " + r.getResponse().getContentAsString());
            assertEquals(PRIORITY_MESSAGE, message(r), "priority " + e.getKey());
            assertEquals(before, listing(TECH).size(), "no job created for " + e.getKey());
        }
    }

    @Test
    void F4_EC_6_InvalidPriorityNamesTheFieldAndNeverEchoesTheValue() throws Exception {
        String[][] sent = {{"\"zq-secret-P9\"", "zq-secret"}, {"98765", "98765"}, {"[\"zq-arr\"]", "zq-arr"},
                {"{\"zq-key\":\"zq-val\"}", "zq-"}, {"null", "null"}, {"\"p1\"", "p1"}, {"\" P1\"", " P1 "}};
        for (String[] s : sent) {
            MvcResult r = book(s[0], T0);
            assertBadRequestNaming(r, "priority", s[1]);
        }
    }

    @Test
    void F4_NFR_2_PriorityErrorHasNoInternalsAndNoRejectedValue() throws Exception {
        MvcResult r = book("\"Q7-rejected-value\"", T0);
        assertEquals(400, code(r));
        String m = message(r);
        assertEquals(PRIORITY_MESSAGE, m);
        assertNoInternals(m);
        assertNotContains(m, "Q7-rejected-value");
        assertFalse_noStackInBody(r);
    }

    private void assertFalse_noStackInBody(MvcResult r) throws Exception {
        String raw = r.getResponse().getContentAsString();
        assertTrue(!raw.contains("Exception") && !raw.contains("\tat ") && !raw.contains("com.serviceforge"), raw);
    }

    @Test
    void F4_AC_4_PriorityInStatusChangeBodyIsIgnored() throws Exception {
        long id = bookOk("P2", T0);
        MvcResult r = patchRaw(String.valueOf(id), "{\"status\":\"COMPLETED\",\"priority\":\"P1\"}");
        assertEquals(200, code(r), r.getResponse().getContentAsString());
        assertEquals("P2", body(r).path("priority").asString());
        assertEquals("P2", jobFromListing(TECH, id).path("priority").asString());
    }

    @Test
    void F4_AC_5_CreatedAtIsTheClockNotTheStartTime() throws Exception {
        clock().set(LocalDateTime.of(2026, 12, 17, 10, 0, 0));
        MvcResult r = postRaw(bookingJson(TECH, "\"F4 five\"", LocalDateTime.of(2026, 12, 30, 9, 0),
                LocalDateTime.of(2026, 12, 30, 10, 0), "\"P1\""));
        assertEquals(201, code(r), r.getResponse().getContentAsString());
        assertEquals(LocalDateTime.of(2026, 12, 17, 10, 0, 0), dt(body(r).path("createdAt")));
        assertEquals(LocalDateTime.of(2026, 12, 17, 14, 0, 0), dt(body(r).path("slaDueAt")));
        assertEquals(LocalDateTime.of(2026, 12, 17, 10, 0, 0),
                dt(jobFromListing(TECH, body(r).path("id").asLong()).path("createdAt")));
    }

    @Test
    void F4_AC_19_BookingResponseHasFiveFieldsAndClosedAtNull() throws Exception {
        MvcResult r = book("\"P1\"", T0);
        assertEquals(201, code(r));
        JsonNode j = body(r);
        assertSixFieldsKept(j);
        assertFiveFields(j);
        assertEquals("P1", j.path("priority").asString());
        assertEquals(T0, dt(j.path("createdAt")));
        assertEquals(T0.plusHours(4), dt(j.path("slaDueAt")));
        assertEquals("ON_TRACK", j.path("slaState").asString());
        assertTrue(j.path("closedAt").isNull(), "closedAt must be present and null: " + j);
        assertEquals("SCHEDULED", j.path("status").asString());
    }

    @Test
    void F4_AC_29_InvalidPriorityBeats404ButValidPriorityStill404() throws Exception {
        LocalDateTime s = freeDay().atTime(9, 0);
        int total = totalJobs();
        MvcResult bad = postRaw(bookingJson(9999, "\"F4 x\"", s, s.plusHours(1), "\"P4\""));
        assertBadRequestNaming(bad, "priority", "P4");
        assertEquals(PRIORITY_MESSAGE, message(bad));
        MvcResult ok = postRaw(bookingJson(9999, "\"F4 x\"", s, s.plusHours(1), "\"P1\""));
        assertEquals(404, code(ok), ok.getResponse().getContentAsString());
        assertEquals(total, totalJobs());
    }

    @Test
    void F4_AC_29_InvalidPriorityBeats409AndCreatesNoJob() throws Exception {
        long id = bookOk("P3", T0);
        JsonNode first = jobFromListing(TECH, id);
        LocalDateTime start = LocalDateTime.parse(first.path("startTime").asString());
        LocalDateTime end = LocalDateTime.parse(first.path("endTime").asString());
        int before = listing(TECH).size();
        MvcResult r = postRaw(bookingJson(TECH, "\"F4 clash\"", start, end, "\"P4\""));
        assertBadRequestNaming(r, "priority", "P4");
        assertEquals(before, listing(TECH).size());
    }

    @Test
    void F4_AC_30_ConflictWithValidPriorityIs409AndCreatesNoJob() throws Exception {
        long id = bookOk("P2", T0);
        JsonNode first = jobFromListing(TECH, id);
        LocalDateTime start = LocalDateTime.parse(first.path("startTime").asString());
        LocalDateTime end = LocalDateTime.parse(first.path("endTime").asString());
        int before = listing(TECH).size();
        MvcResult r = postRaw(bookingJson(TECH, "\"F4 clash\"", start, end, "\"P1\""));
        assertEquals(409, code(r), r.getResponse().getContentAsString());
        assertEquals(before, listing(TECH).size());
    }

    @Test
    void F4_AC_31_BlankCustomerNameBeatsInvalidPriority() throws Exception {
        LocalDateTime s = freeDay().atTime(9, 0);
        int before = listing(TECH).size();
        MvcResult withBad = postRaw(bookingJson(TECH, "\"  \"", s, s.plusHours(1), "\"P4\""));
        MvcResult withGood = postRaw(bookingJson(TECH, "\"  \"", s, s.plusHours(1), "\"P1\""));
        assertEquals(400, code(withBad));
        assertEquals(400, code(withGood));
        assertEquals(message(withGood), message(withBad), "the existing customerName message is reported");
        assertTrue(message(withBad).contains("customerName"), message(withBad));
        assertTrue(!message(withBad).contains("priority"), message(withBad));
        assertEquals(before, listing(TECH).size());
    }

    @Test
    void F4_EC_7_MalformedJsonKeepsTheSharedMessage() throws Exception {
        assertMalformed(postRaw("{\"technicianId\": 3, \"customerName\": "));
        assertMalformed(postRaw("{\"priority\": \"P1\", oops"));
    }

    @Test
    void F4_EC_8_PastStartTimeIsAllowedAndCreatedAtIsStillTheClock() throws Exception {
        clock().set(T0);
        LocalDateTime start = LocalDateTime.of(2020, 1, 6, 9, 0).plusDays(freeDay().getDayOfYear() % 300 * 2L);
        MvcResult r = postRaw(bookingJson(TECH, "\"F4 past\"", start, start.plusHours(1), "\"P1\""));
        assertEquals(201, code(r), r.getResponse().getContentAsString());
        assertEquals(T0, dt(body(r).path("createdAt")));
        assertEquals(start, dt(body(r).path("startTime")));
    }
}
