package com.serviceforge.controller;

import com.serviceforge.testsupport.Feature4Clock;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MvcResult;
import tools.jackson.databind.JsonNode;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.concurrent.atomic.AtomicInteger;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;

/** Helpers for the independent Feature 4 HTTP tests (no test methods). Uses the @Primary Feature4Clock. */
abstract class Feature4HttpSupport extends Feature3HttpSupport {

    static final String PRIORITY_MESSAGE = "priority must be P1, P2 or P3";
    static final LocalDateTime T0 = LocalDateTime.of(2026, 12, 17, 10, 0, 0);
    private static final AtomicInteger DAY = new AtomicInteger();

    @Autowired
    protected org.springframework.context.ApplicationContext context;

    protected Feature4Clock clock() {
        return (Feature4Clock) context.getBean(java.time.Clock.class);
    }

    /** A free, unique day far in the future, so bookings never conflict across tests. */
    protected static LocalDate freeDay() {
        return LocalDate.of(2041, 1, 1).plusDays(DAY.incrementAndGet());
    }

    /** Raw booking JSON; priorityJson null leaves the key out. */
    protected static String bookingJson(long tech, String customer, LocalDateTime start, LocalDateTime end,
                                        String priorityJson) {
        String p = priorityJson == null ? "" : ", \"priority\": " + priorityJson;
        return "{\"technicianId\": " + tech + ", \"customerName\": " + customer
                + ", \"startTime\": \"" + start + "\", \"endTime\": \"" + end + "\"" + p + "}";
    }

    protected MvcResult postRaw(String json) throws Exception {
        return mockMvc.perform(post("/api/jobs").contentType(MediaType.APPLICATION_JSON).content(json)).andReturn();
    }

    /** Books a one-hour job on a fresh day for technician 3 with the clock at {@code now}. */
    protected MvcResult book(String priorityJson, LocalDateTime now) throws Exception {
        clock().set(now);
        LocalDateTime start = freeDay().atTime(9, 0);
        return postRaw(bookingJson(TECH, "\"F4 customer\"", start, start.plusHours(1), priorityJson));
    }

    protected long bookOk(String priority, LocalDateTime now) throws Exception {
        MvcResult r = book(priority == null ? null : "\"" + priority + "\"", now);
        assertEquals(201, code(r), r.getResponse().getContentAsString());
        return body(r).path("id").asLong();
    }

    protected static LocalDateTime dt(JsonNode n) {
        assertTrue(n.isString(), "expected an ISO text date-time but was " + n);
        return LocalDateTime.parse(n.asString());
    }

    protected void assertFiveFields(JsonNode job) {
        for (String f : new String[]{"priority", "createdAt", "slaDueAt", "slaState", "closedAt"}) {
            assertTrue(job.has(f), "missing field " + f + " in " + job);
        }
    }

    protected static void assertSixFieldsKept(JsonNode job) {
        for (String f : new String[]{"id", "technicianId", "customerName", "startTime", "endTime", "status"}) {
            assertTrue(job.has(f), "missing existing field " + f + " in " + job);
        }
    }

    protected static void assertNotContains(String text, String value) {
        assertFalse(text.contains(value), "message must not echo '" + value + "': " + text);
    }
}
