package com.serviceforge.controller;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Helpers for the Feature 5 error tests (T-8). No test methods. Real HTTP only. */
abstract class Feature5HttpErrorsSupport extends Feature5HttpSupport {

    protected String message(Reply r) {
        return r.json().path("message").asText("");
    }

    /** 400 whose message names the given parameter and holds no class or package name. */
    protected void rejects(String query, String name, String... mustNotName) throws Exception {
        Reply r = get(query);
        assertEquals(400, r.status(), query + " -> " + r.body());
        String m = message(r);
        assertFalse(m.isBlank(), query + " has no message");
        assertTrue(m.contains(name), query + " message does not name " + name + ": " + m);
        for (String other : mustNotName) {
            assertFalse(m.contains(other), query + " message names " + other + ": " + m);
        }
        assertNoInternals(query, m);
    }

    protected void assertNoInternals(String query, String m) {
        assertFalse(m.contains("java.") || m.contains("com.serviceforge") || m.contains("org.springframework")
                || m.contains("Exception"), query + " message leaks internals: " + m);
    }

    /** Each query must be rejected with 400 naming the parameter written before its first '='. */
    protected void rejectsEach(String... queries) throws Exception {
        Map<Long, String> before = snapshot();
        for (String q : queries) {
            rejects(q, q.substring(0, q.indexOf('=')));
        }
        assertEquals(before, snapshot(), "store changed");
    }

    protected void notFound(String id) throws Exception {
        Reply r = get("technicianId=" + id);
        assertEquals(404, r.status(), id + " -> " + r.body());
        assertEquals("No technician with id " + id, message(r));
    }
}