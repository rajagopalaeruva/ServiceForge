package com.serviceforge.controller;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.fasterxml.jackson.annotation.JsonIgnore;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.json.JsonTest;
import tools.jackson.databind.json.JsonMapper;

/**
 * T-vjackson (ADR-027 DR-2, DR-3): with the context's own JSON mapper, a missing key does not call
 * the setter, a JSON null calls it with null, and a flag key in the body does not change the flag.
 * Uses a test-local body class of the same shape as BookJobRequest's priority property.
 */
@JsonTest
class Adr027JacksonPremiseTest {

    static class ProbeBody {
        private Object priority;
        private boolean prioritySent;

        public Object getPriority() {
            return priority;
        }

        public void setPriority(Object priority) {
            this.priority = priority;
            this.prioritySent = true;
        }

        @JsonIgnore
        public boolean isPrioritySent() {
            return prioritySent;
        }

        @JsonIgnore
        public void setPrioritySent(boolean prioritySent) {
            this.prioritySent = prioritySent;
        }
    }

    @Autowired
    private JsonMapper objectMapper;

    @Test
    void F4_AC_2_JacksonMissingKey() {
        ProbeBody body = objectMapper.readValue("{\"customerName\":\"x\"}", ProbeBody.class);
        assertFalse(body.isPrioritySent());
        assertNull(body.getPriority());
    }

    @Test
    void F4_AC_3_JacksonNullKey() {
        ProbeBody body = objectMapper.readValue("{\"priority\":null}", ProbeBody.class);
        assertTrue(body.isPrioritySent());
        assertNull(body.getPriority());
    }

    @Test
    void F4_EC_6_JacksonFlagKeyIgnored() {
        ProbeBody body = objectMapper.readValue("{\"prioritySent\":true}", ProbeBody.class);
        assertFalse(body.isPrioritySent());
    }
}