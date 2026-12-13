package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.web.servlet.MvcResult;

import java.time.Duration;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Feature 6, u-1: tests that need a pristine seed (exact counts of technicians 1, 2, 3, all SCHEDULED).
 * Plan section 2.6 "U-1 pristine": a fresh context before this class.
 */
@SpringBootTest
@AutoConfigureMockMvc
@DirtiesContext(classMode = DirtiesContext.ClassMode.BEFORE_CLASS)
class F6TechnicianJobsPagingPristineHttpTest extends F6PagingSupport {

    @Test
    void F6_AC_1_ac01_responseIsAnObjectWithTheFiveKeys() throws Exception {
        MvcResult r = call(2, null);
        assertEquals(200, r.getResponse().getStatus());
        JsonNode b = body(r);
        assertTrue(b.isObject());
        assertFalse(b.isArray());
        for (String key : new String[] {"items", "page", "size", "totalItems", "totalPages"}) {
            assertTrue(b.has(key), "missing key " + key);
        }
        assertTrue(b.get("items").isArray());
    }

    @Test
    void F6_AC_2_ac02_defaultsArePage0Size20() throws Exception {
        JsonNode b = ok(2, null);
        assertEquals(0, b.get("page").asInt());
        assertEquals(20, b.get("size").asInt());
        assertEquals(20, b.get("items").size());
        assertEquals(45, b.get("totalItems").asInt());
        assertEquals(3, b.get("totalPages").asInt());
    }

    @Test
    void F6_AC_3_ac03_seedJobsKeepTheirSixFieldsAndOrder() throws Exception {
        String d = LocalDate.now().toString();
        JsonNode t1 = ok(1, null).get("items");
        assertEquals(2, t1.size());
        assertJob(t1.get(0), 1, 1, "Acme Corp", d + "T09:00", d + "T11:00");
        assertJob(t1.get(1), 2, 1, "Northwind Traders", d + "T14:00", d + "T15:30");
        JsonNode t2 = ok(2, null).get("items");
        assertJob(t2.get(0), 3, 2, "Globex", d + "T10:00", d + "T12:00");
    }

    private void assertJob(JsonNode j, long id, long tech, String customer, String start, String end) {
        assertEquals(6, j.size(), "exactly six fields: " + j);
        for (String f : new String[] {"id", "technicianId", "customerName", "startTime", "endTime", "status"}) {
            assertTrue(j.has(f), "missing field " + f);
        }
        assertEquals(id, j.get("id").asLong());
        assertEquals(tech, j.get("technicianId").asLong());
        assertEquals(customer, j.get("customerName").asText());
        assertEquals("SCHEDULED", j.get("status").asText());
        assertTrue(j.get("startTime").asText().startsWith(start), "startTime " + j.get("startTime") + " vs " + start);
        assertTrue(j.get("endTime").asText().startsWith(end), "endTime " + j.get("endTime") + " vs " + end);
    }

    @Test
    void F6_AC_4_ac04_lastPageHasFiveItems() throws Exception {
        JsonNode b = ok(2, "page=2&size=20");
        assertEquals(5, b.get("items").size());
        assertEquals(2, b.get("page").asInt());
        assertEquals(45, b.get("totalItems").asInt());
        assertEquals(3, b.get("totalPages").asInt());
    }

    @Test
    void F6_AC_5_ac05_size100ReturnsAll45OnOnePage() throws Exception {
        JsonNode b = ok(2, "page=0&size=100");
        assertEquals(45, b.get("items").size());
        assertEquals(100, b.get("size").asInt());
        assertEquals(1, b.get("totalPages").asInt());
    }

    @Test
    void F6_AC_6_ac06_size100AcceptedSize101Rejected() throws Exception {
        assertEquals(200, call(2, "size=100").getResponse().getStatus());
        MvcResult r = call(2, "size=101");
        assertApiError(r, 400, "size");
    }

    @Test
    void F6_AC_7_ac07_sizeOneAcceptedZeroAndNegativeRejected() throws Exception {
        assertEquals(1, ok(2, "size=1").get("items").size());
        assertApiError(call(2, "size=0"), 400, "size");
        assertApiError(call(2, "size=-1"), 400, "size");
    }

    @Test
    void F6_AC_10_ac10_repeatedPageOrSizeRejected() throws Exception {
        assertApiError(call(2, "page=0&page=1"), 400, "page");
        assertApiError(call(2, "size=10&size=20"), 400, "size");
    }

    @Test
    void F6_AC_11_ac11_unknownParameterIsIgnored() throws Exception {
        MvcResult plain = call(2, null);
        MvcResult withFoo = call(2, "foo=bar");
        assertEquals(200, withFoo.getResponse().getStatus());
        assertEquals(body(plain), body(withFoo));
    }

    @Test
    void F6_AC_12_ac12_pageBeyondTheLastIsEmptyWithTrueTotals() throws Exception {
        JsonNode b = ok(2, "page=99");
        assertEquals(0, b.get("items").size());
        assertEquals(99, b.get("page").asInt());
        assertEquals(45, b.get("totalItems").asInt());
        assertEquals(3, b.get("totalPages").asInt());
    }

    @Test
    void F6_AC_13_ac13_technicianWithNoJobsGetsEmptyPage() throws Exception {
        JsonNode b = ok(3, null);
        assertEquals(0, b.get("items").size());
        assertEquals(0, b.get("totalItems").asInt());
        assertEquals(0, b.get("totalPages").asInt());
    }

    @Test
    void F6_AC_17_ac17_threePagesAreDistinctAndOrdered() throws Exception {
        List<JsonNode> all = new ArrayList<>();
        for (int p = 0; p < 3; p++) {
            ok(2, "page=" + p + "&size=20").get("items").forEach(all::add);
        }
        assertEquals(45, all.size());
        Set<Long> ids = new HashSet<>();
        for (JsonNode j : all) {
            ids.add(j.get("id").asLong());
        }
        assertEquals(45, ids.size());
        for (int i = 1; i < all.size(); i++) {
            LocalDateTime a = LocalDateTime.parse(all.get(i - 1).get("startTime").asText());
            LocalDateTime b = LocalDateTime.parse(all.get(i).get("startTime").asText());
            assertFalse(a.isAfter(b), "startTime order at " + i);
            if (a.equals(b)) {
                assertTrue(all.get(i - 1).get("id").asLong() < all.get(i).get("id").asLong(), "id tie-break at " + i);
            }
        }
    }

    @Test
    void F6_AC_20_ac20_seedOfTechnician2IsExactly45Jobs() throws Exception {
        JsonNode b = ok(2, "size=100");
        assertEquals(45, b.get("totalItems").asInt());
        JsonNode items = b.get("items");
        assertEquals(45, items.size());
        List<LocalDateTime[]> spans = new ArrayList<>();
        for (JsonNode j : items) {
            assertEquals("SCHEDULED", j.get("status").asText());
            spans.add(new LocalDateTime[] {
                    LocalDateTime.parse(j.get("startTime").asText()), LocalDateTime.parse(j.get("endTime").asText())});
        }
        // Buffered-interval rule: [start, end + 45 min) must not overlap another job's start.
        for (int i = 1; i < spans.size(); i++) {
            LocalDateTime prevBufferedEnd = spans.get(i - 1)[1].plusMinutes(45);
            assertFalse(spans.get(i)[0].isBefore(prevBufferedEnd), "buffer violated between items " + (i - 1) + " and " + i);
        }
        // The 44 added jobs: 09:00-10:00 on each date 2040-03-01 .. 2040-04-13.
        Set<LocalDate> expected = new HashSet<>();
        for (LocalDate d = LocalDate.of(2040, 3, 1); !d.isAfter(LocalDate.of(2040, 4, 13)); d = d.plusDays(1)) {
            expected.add(d);
        }
        assertEquals(44, expected.size());
        Set<LocalDate> found = new HashSet<>();
        for (JsonNode j : items) {
            long id = j.get("id").asLong();
            if (id == 3) {
                continue;
            }
            LocalDateTime s = LocalDateTime.parse(j.get("startTime").asText());
            LocalDateTime e = LocalDateTime.parse(j.get("endTime").asText());
            assertEquals(Duration.ofHours(1), Duration.between(s, e));
            assertEquals(9, s.getHour());
            assertEquals(0, s.getMinute());
            found.add(s.toLocalDate());
        }
        assertEquals(expected, found);
        assertEquals(0, ok(3, null).get("totalItems").asInt());
    }

    @Test
    void F6_AC_25_ac25_largestPageNumberDoesNotOverflow() throws Exception {
        JsonNode b = ok(2, "page=2147483647&size=100");
        assertEquals(0, b.get("items").size());
        assertEquals(2147483647, b.get("page").asInt());
        assertEquals(100, b.get("size").asInt());
        assertEquals(45, b.get("totalItems").asInt());
        assertEquals(1, b.get("totalPages").asInt());
        assertEquals(0, ok(2, "page=2147483647&size=1").get("items").size());
    }

    @Test
    void F6_AC_28_ac28_leadingZerosAndMinusZero() throws Exception {
        JsonNode b = ok(2, "page=007&size=007");
        assertEquals(7, b.get("page").asInt());
        assertEquals(7, b.get("size").asInt());
        assertEquals(0, ok(2, "page=-0").get("page").asInt());
        assertApiError(call(2, "size=-0"), 400, "size");
    }
}
