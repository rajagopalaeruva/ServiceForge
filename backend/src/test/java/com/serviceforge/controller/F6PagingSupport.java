package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;

import java.net.URI;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;

/**
 * Shared helpers for the independent Feature 6 paging HTTP tests (no test methods here).
 * Written from spec v0.9 and ADR-020 to ADR-022 only. The query string is passed already
 * encoded, so a value such as %2B1 reaches the server as +1.
 */
abstract class F6PagingSupport {

    @Autowired
    protected MockMvc mockMvc;

    protected final ObjectMapper mapper = new ObjectMapper();

    protected MvcResult call(long technicianId, String query) throws Exception {
        return call(String.valueOf(technicianId), query);
    }

    protected MvcResult call(String idSegment, String query) throws Exception {
        String url = "/api/technicians/" + idSegment + "/jobs" + (query == null || query.isEmpty() ? "" : "?" + query);
        return mockMvc.perform(get(URI.create(url))).andReturn();
    }

    protected JsonNode body(MvcResult result) throws Exception {
        return mapper.readTree(result.getResponse().getContentAsString());
    }

    protected JsonNode ok(long technicianId, String query) throws Exception {
        MvcResult r = call(technicianId, query);
        assertEquals(200, r.getResponse().getStatus(), "status for ?" + query);
        return body(r);
    }

    /** Asserts the status, an ApiError body with a message, and that the message contains the fragment. */
    protected String assertApiError(MvcResult r, int status, String fragment) throws Exception {
        assertEquals(status, r.getResponse().getStatus(), "status");
        JsonNode b = body(r);
        assertTrue(b.isObject(), "body is an object");
        assertFalse(b.has("items"), "items must be absent in an error body");
        assertTrue(b.hasNonNull("message"), "ApiError has a message");
        String message = b.get("message").asText();
        if (fragment != null) {
            assertTrue(message.contains(fragment), "message '" + message + "' should contain '" + fragment + "'");
        }
        return message;
    }

    protected void assertCleanMessage(String message) {
        assertFalse(message.contains("Exception"), "no exception class name: " + message);
        assertFalse(message.contains("java."), "no package name: " + message);
        assertFalse(message.contains("org."), "no package name: " + message);
    }
}
