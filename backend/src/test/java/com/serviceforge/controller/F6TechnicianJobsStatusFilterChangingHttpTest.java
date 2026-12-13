package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.context.TestContext;
import org.springframework.test.context.TestExecutionListeners;
import org.springframework.test.context.support.AbstractTestExecutionListener;
import org.springframework.test.annotation.DirtiesContext.HierarchyMode;
import org.springframework.test.web.servlet.MvcResult;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;

/**
 * Feature 6, u-5: status filter tests that change job statuses (plan T-25, section 2.6
 * "status-changing" class). The context is dropped before and after this class, so no other
 * class sees job X (COMPLETED) or job Y (CANCELLED). Written from spec v0.9 (AC-39, AC-40,
 * AC-41 second part, AC-47, EC-30, EC-37) and ADR-024 only.
 *
 * Setup, once per class: X is the existing 2040-03-01 job of technician 2 and Y the existing
 * 2040-03-02 job, found in the listing. X is moved to COMPLETED and Y to CANCELLED with
 * PATCH /api/jobs/{jobId}/status. Nothing is restored (a closed job never returns to
 * SCHEDULED). After setup technician 2 has 43 SCHEDULED, 1 COMPLETED, 1 CANCELLED, 45 in total.
 * No test depends on method order: each test calls {@link #setUp()}, which runs the setup
 * only the first time.
 */
@SpringBootTest
@AutoConfigureMockMvc
@DirtiesContext(classMode = DirtiesContext.ClassMode.BEFORE_CLASS)
@TestExecutionListeners(listeners = F6TechnicianJobsStatusFilterChangingHttpTest.DirtyAfterClassListener.class,
        mergeMode = TestExecutionListeners.MergeMode.MERGE_WITH_DEFAULTS)
class F6TechnicianJobsStatusFilterChangingHttpTest extends F6PagingSupport {

    /**
     * Equivalent of DirtiesContext(AFTER_CLASS). The annotation is not repeatable and a class can carry
     * only one classMode, so the after-class drop is done by this listener.
     */
    static class DirtyAfterClassListener extends AbstractTestExecutionListener {
        @Override
        public void afterTestClass(TestContext testContext) {
            testContext.markApplicationContextDirty(HierarchyMode.EXHAUSTIVE);
        }
    }

    private static final long TECH = 2L;
    private static Long jobX;
    private static Long jobY;

    private synchronized void setUp() throws Exception {
        if (jobX != null && jobY != null) {
            return;
        }
        JsonNode all = ok(TECH, "size=100");
        assertEquals(45, all.get("totalItems").asInt(), "pristine seed expected before the setup");
        long x = idStartingWith(all.get("items"), "2040-03-01");
        long y = idStartingWith(all.get("items"), "2040-03-02");
        move(x, "COMPLETED");
        move(y, "CANCELLED");
        jobX = x;
        jobY = y;
    }

    private long idStartingWith(JsonNode items, String datePrefix) {
        for (JsonNode j : items) {
            if (j.get("startTime").asText().startsWith(datePrefix)) {
                return j.get("id").asLong();
            }
        }
        throw new AssertionError("no job of technician 2 starts on " + datePrefix);
    }

    private void move(long jobId, String target) throws Exception {
        MvcResult r = mockMvc.perform(patch("/api/jobs/" + jobId + "/status")
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"status\": \"" + target + "\"}")).andReturn();
        assertEquals(200, r.getResponse().getStatus(), "PATCH to " + target + ": " + r.getResponse().getContentAsString());
        assertEquals(target, body(r).get("status").asText());
    }

    private List<Long> ids(JsonNode items) {
        List<Long> out = new ArrayList<>();
        for (JsonNode j : items) {
            out.add(j.get("id").asLong());
        }
        return out;
    }

    private void assertTotals(JsonNode b, int page, int totalItems, int totalPages) {
        assertEquals(page, b.get("page").asInt(), "page");
        assertEquals(totalItems, b.get("totalItems").asInt(), "totalItems");
        assertEquals(totalPages, b.get("totalPages").asInt(), "totalPages");
    }

    // ---- AC-39 ----
    @Test
    void F6_AC_39_completedGivesExactlyJobX() throws Exception {
        setUp();
        JsonNode b = ok(TECH, "status=COMPLETED");
        assertEquals(List.of(jobX), ids(b.get("items")));
        assertEquals("COMPLETED", b.get("items").get(0).get("status").asText());
        assertTotals(b, 0, 1, 1);
    }

    @Test
    void F6_AC_39_cancelledGivesExactlyJobY() throws Exception {
        setUp();
        JsonNode b = ok(TECH, "status=CANCELLED");
        assertEquals(List.of(jobY), ids(b.get("items")));
        assertEquals("CANCELLED", b.get("items").get(0).get("status").asText());
        assertTotals(b, 0, 1, 1);
    }

    @Test
    void F6_AC_39_scheduledWithSize100Gives43WithoutXAndY() throws Exception {
        setUp();
        JsonNode b = ok(TECH, "status=SCHEDULED&size=100");
        assertEquals(43, b.get("items").size());
        List<Long> got = ids(b.get("items"));
        assertFalse(got.contains(jobX), "job X must not be listed as SCHEDULED");
        assertFalse(got.contains(jobY), "job Y must not be listed as SCHEDULED");
        for (JsonNode j : b.get("items")) {
            assertEquals("SCHEDULED", j.get("status").asText());
        }
        assertTotals(b, 0, 43, 1);
    }

    @Test
    void F6_AC_39_noStatusWithSize100Gives45() throws Exception {
        setUp();
        JsonNode b = ok(TECH, "size=100");
        assertEquals(45, b.get("items").size());
        assertTotals(b, 0, 45, 1);
    }

    // ---- AC-40 ----
    @Test
    void F6_AC_40_scheduledPage2Size20Gives3ItemsAndTotalPages3() throws Exception {
        setUp();
        JsonNode b = ok(TECH, "status=SCHEDULED&page=2&size=20");
        assertEquals(3, b.get("items").size());
        assertEquals(20, b.get("size").asInt());
        assertTotals(b, 2, 43, 3);
    }

    @Test
    void F6_AC_40_scheduledPage0Size22Gives22ItemsAndTotalPages2() throws Exception {
        setUp();
        JsonNode b = ok(TECH, "status=SCHEDULED&page=0&size=22");
        assertEquals(22, b.get("items").size());
        assertEquals(22, b.get("size").asInt());
        assertTotals(b, 0, 43, 2);
    }

    // ---- AC-41 second part (EC-30) ----
    @Test
    void F6_AC_41_ec30_completedPage1IsEmptyWithTotalItems1() throws Exception {
        setUp();
        JsonNode b = ok(TECH, "status=COMPLETED&page=1");
        assertEquals(0, b.get("items").size());
        assertTrue(b.get("items").isArray(), "items is an array");
        assertTotals(b, 1, 1, 1);
    }

    // ---- AC-47 (EC-37) ----
    @Test
    void F6_AC_47_ec37_filteredPagesEqualUnfilteredOrderMinusXAndY() throws Exception {
        setUp();
        // unfiltered listing, all pages (size 20: pages 0 to 2)
        List<Long> unfiltered = new ArrayList<>();
        List<String> starts = new ArrayList<>();
        for (int p = 0; p < 3; p++) {
            JsonNode b = ok(TECH, "page=" + p + "&size=20");
            for (JsonNode j : b.get("items")) {
                unfiltered.add(j.get("id").asLong());
                starts.add(j.get("startTime").asText());
            }
        }
        assertEquals(45, unfiltered.size());
        // order is startTime ascending, ties by id ascending
        for (int i = 1; i < unfiltered.size(); i++) {
            int c = starts.get(i - 1).compareTo(starts.get(i));
            assertTrue(c < 0 || (c == 0 && unfiltered.get(i - 1) < unfiltered.get(i)),
                    "unfiltered order at index " + i);
        }
        List<Long> expected = new ArrayList<>(unfiltered);
        expected.remove(jobX);
        expected.remove(jobY);
        assertEquals(43, expected.size());

        List<Long> filtered = new ArrayList<>();
        for (int p = 0; p < 3; p++) {
            JsonNode b = ok(TECH, "status=SCHEDULED&page=" + p + "&size=20");
            filtered.addAll(ids(b.get("items")));
        }
        Set<Long> distinct = new HashSet<>(filtered);
        assertEquals(43, filtered.size(), "43 ids over three pages");
        assertEquals(43, distinct.size(), "no overlap between pages");
        assertEquals(expected, filtered, "same ids in the same order as the unfiltered listing minus X and Y");
    }
}
