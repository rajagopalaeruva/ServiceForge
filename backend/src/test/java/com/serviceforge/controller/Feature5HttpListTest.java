package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.serviceforge.model.JobStatus;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Feature 5, T-7 part 1: list shape, default order, filters, paging. Real HTTP, random port. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class Feature5HttpListTest extends Feature5HttpSupport {

    private static LocalDateTime day(int year) {
        return LocalDateTime.of(year, 3, 1, 9, 0);
    }

    @Test
    void F5_AC_1_listReturnsPagedShape() throws Exception {
        newJob(3L, "F5 AC1", day(2051), JobStatus.SCHEDULED);
        Reply r = get(null);
        assertEquals(200, r.status());
        JsonNode j = r.json();
        assertTrue(j.path("items").isArray());
        assertEquals(0, j.path("page").asInt());
        assertEquals(20, j.path("size").asInt());
        assertTrue(j.has("totalItems"));
        assertTrue(j.has("totalPages"));
        assertTrue(j.path("items").size() <= 20);
        assertTrue(j.path("items").size() > 0);
    }

    @Test
    void F5_AC_2_walkIsStrictlyAscendingWithoutDuplicates() throws Exception {
        long a = newJob(3L, "Zed", day(2052), JobStatus.SCHEDULED);
        long b = newJob(3L, "adam", day(2053), JobStatus.COMPLETED);
        long c = newJob(2L, "Mid", day(2054), JobStatus.CANCELLED);
        JsonNode first = get("size=100").json();
        long total = first.path("totalItems").asLong();
        List<JsonNode> all = walk(null);
        assertEquals(total, all.size());
        long prev = Long.MIN_VALUE;
        List<Long> seen = new ArrayList<>();
        for (JsonNode n : all) {
            long id = n.path("id").asLong();
            assertTrue(id > prev, "ids not strictly ascending at " + id);
            prev = id;
            seen.add(id);
        }
        assertTrue(seen.contains(a) && seen.contains(b) && seen.contains(c));
    }

    @Test
    void F5_AC_3_statusFilterReturnsOnlyThatStatus() throws Exception {
        long done = newJob(1L, "F5 AC3 done", day(2055), JobStatus.COMPLETED);
        newJob(1L, "F5 AC3 sched", day(2056), JobStatus.SCHEDULED);
        List<JsonNode> items = walk("status=COMPLETED");
        List<Long> ids = new ArrayList<>();
        for (JsonNode n : items) {
            assertEquals("COMPLETED", n.path("status").asText());
            ids.add(n.path("id").asLong());
        }
        assertTrue(ids.contains(done));
    }

    @Test
    void F5_AC_4_technicianFilterReturnsOnlyThatTechnician() throws Exception {
        newJob(1L, "F5 AC4 t1", day(2057), JobStatus.SCHEDULED);
        long t2 = newJob(2L, "F5 AC4 t2", day(2058), JobStatus.SCHEDULED);
        List<JsonNode> items = walk("technicianId=2");
        List<Long> ids = new ArrayList<>();
        for (JsonNode n : items) {
            assertEquals(2L, n.path("technicianId").asLong());
            ids.add(n.path("id").asLong());
        }
        assertTrue(ids.contains(t2));
    }

    @Test
    void F5_AC_5_bothFiltersApplyTogether() throws Exception {
        long match = newJob(1L, "F5 AC5 match", day(2059), JobStatus.COMPLETED);
        long onlyStatus = newJob(2L, "F5 AC5 status only", day(2060), JobStatus.COMPLETED);
        long onlyTech = newJob(1L, "F5 AC5 tech only", day(2061), JobStatus.CANCELLED);
        List<Long> ids = new ArrayList<>();
        for (JsonNode n : walk("status=COMPLETED&technicianId=1")) {
            assertEquals("COMPLETED", n.path("status").asText());
            assertEquals(1L, n.path("technicianId").asLong());
            ids.add(n.path("id").asLong());
        }
        assertTrue(ids.contains(match));
        assertFalse(ids.contains(onlyStatus));
        assertFalse(ids.contains(onlyTech));
    }

    @Test
    void F5_AC_6_unfilteredTotalEqualsStoreSize() throws Exception {
        newJob(3L, "F5 AC6", day(2062), JobStatus.SCHEDULED);
        long expected = storeJobs().size();
        JsonNode j = get("size=100").json();
        assertEquals(expected, j.path("totalItems").asLong());
    }

    @Test
    void F5_AC_7_secondPageOfTwoHoldsThirdAndFourthMatch() throws Exception {
        for (int i = 0; i < 4; i++) {
            newJob(3L, "F5 AC7 " + i, day(2063 + i), JobStatus.SCHEDULED);
        }
        List<Long> expectedAll = storeIds(3L, null);
        assertTrue(expectedAll.size() >= 3);
        JsonNode j = get("technicianId=3&size=2&page=1").json();
        List<Long> expected = expectedAll.subList(2, Math.min(4, expectedAll.size()));
        assertEquals(expected, ids(j.path("items")));
        assertEquals(1, j.path("page").asInt());
        assertEquals(2, j.path("size").asInt());
        assertEquals(expectedAll.size(), j.path("totalItems").asLong());
        assertEquals((expectedAll.size() + 1) / 2, j.path("totalPages").asInt());
    }

    @Test
    void F5_AC_8_pageAfterLastIsEmptyWithRealTotal() throws Exception {
        newJob(3L, "F5 AC8", day(2070), JobStatus.SCHEDULED);
        JsonNode first = get("technicianId=3&size=2").json();
        long n = first.path("totalItems").asLong();
        int lastPlusOne = first.path("totalPages").asInt();
        assertEquals((n + 1) / 2, lastPlusOne);
        Reply r = get("technicianId=3&size=2&page=" + lastPlusOne);
        assertEquals(200, r.status());
        assertEquals(0, r.json().path("items").size());
        assertEquals(n, r.json().path("totalItems").asLong());
    }

    @Test
    void F5_AC_9_filterMatchingNothingGivesEmptyPage() throws Exception {
        JsonNode j = emptyCombo();
        assertEquals(0, j.path("items").size());
        assertEquals(0, j.path("totalItems").asLong());
        assertEquals(0, j.path("totalPages").asInt());
    }

    @Test
    void F5_AC_10_sizeOneAndHundredAreEchoed() throws Exception {
        newJob(3L, "F5 AC10", day(2071), JobStatus.SCHEDULED);
        Reply a = get("size=100");
        Reply b = get("size=1");
        assertEquals(200, a.status());
        assertEquals(200, b.status());
        assertEquals(100, a.json().path("size").asInt());
        assertEquals(1, b.json().path("size").asInt());
    }

    @Test
    void F5_AC_26_defaultOrderIsIdAscending() throws Exception {
        // customer names and start times run opposite to the id order, so only id order passes
        newJob(3L, "Zzz", day(2075), JobStatus.SCHEDULED);
        newJob(3L, "Mmm", day(2074), JobStatus.SCHEDULED);
        newJob(3L, "Aaa", day(2073), JobStatus.SCHEDULED);
        List<Long> got = new ArrayList<>();
        for (JsonNode n : walk(null)) {
            got.add(n.path("id").asLong());
        }
        List<Long> sorted = new ArrayList<>(got);
        sorted.sort(Long::compare);
        assertEquals(sorted, got);
        assertEquals(storeIds(null, null), got);
    }

    @Test
    void F5_EC_1_sizeExactlyOneHundredIsAccepted() throws Exception {
        Reply r = get("size=100");
        assertEquals(200, r.status());
        assertEquals(100, r.json().path("size").asInt());
    }

    @Test
    void F5_EC_4_pageFarBeyondEndIsEmptyWithRealTotals() throws Exception {
        newJob(3L, "F5 EC4", day(2076), JobStatus.SCHEDULED);
        JsonNode base = get("technicianId=3&size=5").json();
        Reply r = get("technicianId=3&size=5&page=1000000");
        assertEquals(200, r.status());
        assertEquals(0, r.json().path("items").size());
        assertEquals(base.path("totalItems").asLong(), r.json().path("totalItems").asLong());
        assertEquals(base.path("totalPages").asInt(), r.json().path("totalPages").asInt());
    }

    @Test
    void F5_EC_9_filtersMatchingNothingGiveEmptyItemsAndZeroPages() throws Exception {
        JsonNode j = emptyCombo();
        assertEquals(0, j.path("items").size());
        assertEquals(0, j.path("totalPages").asInt());
    }

    /** Finds a status and technician combination with no job in the store and requests it. */
    private JsonNode emptyCombo() throws Exception {
        for (long tech = 1; tech <= 3; tech++) {
            for (JobStatus s : JobStatus.values()) {
                if (storeIds(tech, s).isEmpty()) {
                    Reply r = get("status=" + s + "&technicianId=" + tech);
                    assertEquals(200, r.status());
                    return r.json();
                }
            }
        }
        throw new AssertionError("precondition: no empty status and technician combination in the store");
    }
}
