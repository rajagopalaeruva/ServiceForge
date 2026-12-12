package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.MockMvc;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;

/**
 * T-v4 (a), ADR-018 DR-3 and DR-16: the whole context starts with the two-constructor controllers and
 * no test Clock, and the list endpoint answers 200 with the SLA fields. This shows Spring picked the
 * {@code @Autowired} constructor (the production wiring). Real clock: only presence and types are
 * asserted, never a breach value.
 */
@SpringBootTest
@AutoConfigureMockMvc
class Adr018WiringNoTestClockHttpTest {

    @Autowired
    private MockMvc mockMvc;

    @Test
    void ADR018_DR3_contextStartsAndListEndpointReturns200WithSlaFields() throws Exception {
        String body = mockMvc.perform(get("/api/technicians/3/jobs"))
                .andReturn().getResponse().getContentAsString();
        var response = mockMvc.perform(get("/api/technicians/1/jobs")).andReturn().getResponse();

        assertEquals(200, response.getStatus());
        JsonNode jobs = new ObjectMapper().readTree(response.getContentAsString());
        assertTrue(jobs.isArray() && jobs.size() > 0, "technician 1 has seeded jobs");
        for (JsonNode job : jobs) {
            assertTrue(job.path("slaDeadline").isTextual(), "slaDeadline present as text");
            assertTrue(job.path("slaBreached").isBoolean(), "slaBreached present as boolean");
        }
        assertTrue(new ObjectMapper().readTree(body).isArray(), "technician 3 list is an array");
    }
}
