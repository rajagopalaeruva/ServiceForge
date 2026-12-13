package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.MvcResult;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;

/**
 * Feature 6, u-1: tests with no exact-count assumption (plan section 2.6 "U-1 other"; no annotation).
 */
@SpringBootTest
@AutoConfigureMockMvc
class F6TechnicianJobsPagingHttpTest extends F6PagingSupport {

    private static final String NO_TECH = "No technician with id 999999";

    @Test
    void F6_AC_8_ac08_page0AcceptedNegativePageRejected() throws Exception {
        assertEquals(200, call(1, "page=0").getResponse().getStatus());
        assertApiError(call(1, "page=-1"), 400, "page");
    }

    @Test
    void F6_AC_9_ac09_malformedValuesAreRejectedNamingTheParameter() throws Exception {
        String[][] cases = {
                {"page=abc", "page"}, {"size=abc", "size"}, {"page=1.5", "page"}, {"size=", "size"},
                {"page=", "page"}, {"page=99999999999", "page"}, {"page=%2B1", "page"}, {"size=%2B1", "size"},
                {"page=%201", "page"}, {"size=1%20", "size"}, {"page=1e2", "page"}};
        for (String[] c : cases) {
            String message = assertApiError(call(2, c[0]), 400, c[1]);
            assertCleanMessage(message);
        }
    }

    @Test
    void F6_AC_14_ac14_unknownTechnicianIs404() throws Exception {
        MvcResult r = call(999999, null);
        assertEquals(NO_TECH, assertApiError(r, 404, NO_TECH));
    }

    @Test
    void F6_AC_15_ac15_unknownTechnicianBeatsInvalidPaging() throws Exception {
        MvcResult r = call(999999, "page=-1&size=0");
        assertEquals(NO_TECH, assertApiError(r, 404, NO_TECH));
    }

    @Test
    void F6_AC_16_ac16_pageIsReportedBeforeSize() throws Exception {
        assertApiError(call(1, "page=-1&size=0"), 400, "page");
    }

    @Test
    void F6_AC_19_ac19_requestsChangeNoStoredData() throws Exception {
        String before = snapshot();
        call(2, null);
        call(2, "page=1&size=5");
        call(2, "page=99");
        call(2, "page=-1");
        call(2, "size=101");
        call(2, "page=0&page=1");
        call(999999, "page=-1&size=0");
        assertEquals(before, snapshot());
    }

    private String snapshot() throws Exception {
        StringBuilder sb = new StringBuilder();
        for (int t = 1; t <= 3; t++) {
            sb.append(t).append(':').append(ok(t, "size=100")).append('\n');
        }
        return sb.toString();
    }

    @Test
    void F6_AC_26_ac26_firstInvalidParameterInOrderIsNamed() throws Exception {
        assertApiError(call(2, "page=-1&size=1&size=2"), 400, "page");
        assertApiError(call(2, "page=1&page=2&size=0"), 400, "page");
        assertApiError(call(2, "page=0&size=1&size=2"), 400, "size");
    }

    @Test
    void F6_AC_27_ac27_unknownTechnicianBeatsRepeatedParameter() throws Exception {
        MvcResult r = call(999999, "page=0&page=1");
        assertEquals(NO_TECH, assertApiError(r, 404, NO_TECH));
    }

    @Test
    void F6_AC_29_ac29_otherEndpointsAreUnchanged() throws Exception {
        JsonNode all = mapper.readTree(mockMvc.perform(get("/api/technicians")).andReturn().getResponse().getContentAsString());
        assertTrue(all.isArray());
        assertEquals(3, all.size());
        MvcResult one = mockMvc.perform(get("/api/technicians/1")).andReturn();
        assertEquals(200, one.getResponse().getStatus());
        JsonNode t = body(one);
        assertTrue(t.isObject());
        assertEquals(1, t.get("id").asLong());
        assertApiError(call("abc", null), 400, null);
    }
}
