package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.web.servlet.MvcResult;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Feature 6, u-5: status filter tests that need a pristine seed and change no status
 * (plan T-24, section 2.6 "pristine" class). Technician 1 has jobs 1 and 2, technician 2 has
 * 45 SCHEDULED jobs. Written from spec v0.9 (AC-38, AC-41 first part, AC-42 to AC-46, AC-48,
 * AC-19) and ADR-024 only. The query string is passed already encoded.
 */
@SpringBootTest
@AutoConfigureMockMvc
@DirtiesContext(classMode = DirtiesContext.ClassMode.BEFORE_CLASS)
class F6TechnicianJobsStatusFilterPristineHttpTest extends F6PagingSupport {

    private void assertEmptyPage(JsonNode b, int page, int size) {
        assertEquals(0, b.get("items").size(), "items empty");
        assertEquals(page, b.get("page").asInt());
        assertEquals(size, b.get("size").asInt());
        assertEquals(0, b.get("totalItems").asInt());
        assertEquals(0, b.get("totalPages").asInt());
    }

    // ---- AC-38 (EC-29, EC-40) ----

    @Test
    void F6_AC_38_ec29_scheduledGivesFirstPageOf20WithTotals45And3() throws Exception {
        JsonNode b = ok(2, "status=SCHEDULED");
        assertEquals(20, b.get("items").size());
        for (JsonNode j : b.get("items")) {
            assertEquals("SCHEDULED", j.get("status").asText());
        }
        assertEquals(0, b.get("page").asInt());
        assertEquals(20, b.get("size").asInt());
        assertEquals(45, b.get("totalItems").asInt());
        assertEquals(3, b.get("totalPages").asInt());
    }

    @Test
    void F6_AC_38_ec40_scheduledWithSize100ReturnsAll45OnOnePage() throws Exception {
        JsonNode b = ok(2, "status=SCHEDULED&size=100");
        assertEquals(45, b.get("items").size());
        for (JsonNode j : b.get("items")) {
            assertEquals("SCHEDULED", j.get("status").asText());
        }
        assertEquals(100, b.get("size").asInt());
        assertEquals(45, b.get("totalItems").asInt());
        assertEquals(1, b.get("totalPages").asInt());
    }

    @Test
    void F6_AC_38_ec29_completedGivesEmptyPageWithZeroTotals() throws Exception {
        assertEmptyPage(ok(2, "status=COMPLETED"), 0, 20);
    }

    @Test
    void F6_AC_38_ec29_cancelledGivesEmptyPageWithZeroTotals() throws Exception {
        assertEmptyPage(ok(2, "status=CANCELLED"), 0, 20);
    }

    // ---- AC-41 first part (EC-30) ----

    @Test
    void F6_AC_41_ec30_scheduledPageBeyondLastIsEmptyWithFilteredTotals() throws Exception {
        JsonNode b = ok(2, "status=SCHEDULED&page=99");
        assertEquals(0, b.get("items").size());
        assertEquals(99, b.get("page").asInt());
        assertEquals(45, b.get("totalItems").asInt());
        assertEquals(3, b.get("totalPages").asInt());
    }

    // ---- AC-46 (EC-36) ----

    @Test
    void F6_AC_46_ec36_technician1ScheduledReturnsJobs1And2() throws Exception {
        JsonNode b = ok(1, "status=SCHEDULED");
        assertEquals(2, b.get("items").size());
        assertEquals(1, b.get("items").get(0).get("id").asLong());
        assertEquals(2, b.get("items").get(1).get("id").asLong());
        assertEquals(2, b.get("totalItems").asInt());
        assertEquals(1, b.get("totalPages").asInt());
    }

    @Test
    void F6_AC_46_ec36_technician1CompletedAndCancelledGiveEmptyPages() throws Exception {
        assertEmptyPage(ok(1, "status=COMPLETED"), 0, 20);
        assertEmptyPage(ok(1, "status=CANCELLED"), 0, 20);
    }

    // ---- AC-48 (EC-39) ----

    @Test
    void F6_AC_48_ec39_unknownExtraParameterIsIgnored() throws Exception {
        JsonNode plain = ok(2, "status=SCHEDULED");
        JsonNode extra = ok(2, "status=SCHEDULED&foo=bar");
        assertEquals(plain, extra);
    }

    // ---- AC-42 (EC-32, EC-33) ----

    @Test
    void F6_AC_42_ec32_ec33_everyInvalidSpellingIsA400NamingStatus() throws Exception {
        String[] invalid = {
            "status=scheduled", "status=Scheduled", "status=completed", "status=CANCELED",
            "status=DONE", "status=", "status=%20SCHEDULED", "status=SCHEDULED%20",
            "status=ALL", "status=null"
        };
        for (String q : invalid) {
            MvcResult r = call(2, q);
            String message = assertApiError(r, 400, "status");
            assertCleanMessage(message);
            assertFalse(body(r).has("items"), "no items for ?" + q);
        }
    }

    // ---- AC-43 (EC-31) ----

    @Test
    void F6_AC_43_ec31_repeatedEqualStatusIs400NamingStatus() throws Exception {
        assertApiError(call(2, "status=SCHEDULED&status=SCHEDULED"), 400, "status");
    }

    @Test
    void F6_AC_43_ec31_repeatedDifferentStatusIs400NamingStatus() throws Exception {
        assertApiError(call(2, "status=SCHEDULED&status=COMPLETED"), 400, "status");
    }

    // ---- AC-44 (EC-35) ----

    @Test
    void F6_AC_44_ec35_unknownTechnicianWithInvalidStatusIs404() throws Exception {
        assertEquals("No technician with id 999999",
            assertApiError(call(999999, "status=bad"), 404, null));
    }

    @Test
    void F6_AC_44_ec35_unknownTechnicianWithRepeatedStatusIs404() throws Exception {
        assertEquals("No technician with id 999999",
            assertApiError(call(999999, "status=SCHEDULED&status=COMPLETED"), 404, null));
    }

    @Test
    void F6_AC_44_ec35_unknownTechnicianWithInvalidPageSizeAndStatusIs404() throws Exception {
        assertEquals("No technician with id 999999",
            assertApiError(call(999999, "page=-1&size=0&status=bad"), 404, null));
    }

    // ---- AC-45 (EC-34) ----

    @Test
    void F6_AC_45_ec34_invalidPageIsNamedBeforeStatus() throws Exception {
        assertApiError(call(2, "page=-1&status=bad"), 400, "page");
    }

    @Test
    void F6_AC_45_ec34_invalidSizeIsNamedBeforeStatus() throws Exception {
        assertApiError(call(2, "size=0&status=bad"), 400, "size");
    }

    @Test
    void F6_AC_45_ec34_invalidSizeIsNamedBeforeRepeatedStatus() throws Exception {
        assertApiError(call(2, "size=101&status=SCHEDULED&status=COMPLETED"), 400, "size");
    }

    @Test
    void F6_AC_45_ec34_validPageAndSizeWithBadStatusNamesStatus() throws Exception {
        assertApiError(call(2, "page=0&size=20&status=bad"), 400, "status");
    }

    // ---- AC-19 (EC-19) ----

    @Test
    void F6_AC_19_ec19_statusRequestsValidAndRejectedChangeNoStoredData() throws Exception {
        String before = snapshot();
        call(2, "status=SCHEDULED");
        call(2, "status=SCHEDULED&size=100");
        call(2, "status=COMPLETED");
        call(2, "status=CANCELLED&page=3");
        call(1, "status=SCHEDULED");
        call(2, "status=scheduled");
        call(2, "status=");
        call(2, "status=SCHEDULED&status=COMPLETED");
        call(2, "page=-1&status=bad");
        call(999999, "page=-1&size=0&status=bad");
        assertEquals(before, snapshot());
        assertTrue(before.contains("1:"), "snapshot covers technician 1");
    }

    private String snapshot() throws Exception {
        StringBuilder sb = new StringBuilder();
        for (int t = 1; t <= 3; t++) {
            sb.append(t).append(':').append(ok(t, "size=100")).append('\n');
        }
        return sb.toString();
    }
}
