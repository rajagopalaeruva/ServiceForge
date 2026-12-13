package com.serviceforge.controller;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Documents an accepted behaviour change of the Spring Boot 4.0.10 migration (migration-002, F5-15).
 *
 * A request body with content after the JSON value (for example text, or a second object) returned
 * 201 on Boot 3.2.5 (Jackson 2) and returns 400 "Malformed request body" on Boot 4.0.10 (likely a Jackson 3
 * default, not tested: Jackson 3 probably fails on trailing tokens). The owner accepted this on 2026-12-14: only malformed clients
 * are affected, and Jackson 2 behaviour is not restored. See transformation-notes.md, "Accepted
 * behaviour change (F5-15)". If this test fails, the behaviour changed again; do not "fix" the test
 * without a new decision.
 */
@SpringBootTest
@AutoConfigureMockMvc
class Boot4TrailingContentBehaviourTest {

    @Autowired
    private MockMvc mockMvc;

    @Test
    void F5_15_boot4_trailingTextAfterJobJsonReturns400MalformedRequestBody() throws Exception {
        postJson("/api/jobs", """
                {"technicianId":3,"customerName":"X","startTime":"2032-03-01T09:00:00","endTime":"2032-03-01T10:00:00"} xyz""")
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value("Malformed request body"));
    }

    @Test
    void F5_15_boot4_secondObjectAfterJobJsonReturns400MalformedRequestBody() throws Exception {
        postJson("/api/jobs", """
                {"technicianId":3,"customerName":"X","startTime":"2032-04-01T09:00:00","endTime":"2032-04-01T10:00:00"}{}""")
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value("Malformed request body"));
    }

    @Test
    void F5_15_boot4_trailingTextAfterReservationJsonReturns400MalformedRequestBody() throws Exception {
        postJson("/api/jobs/2/reservations", """
                {"lines":[{"partId":1,"quantity":1}]} xyz""")
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value("Malformed request body"));
    }

    private ResultActions postJson(String url, String json) throws Exception {
        return mockMvc.perform(post(url).contentType(MediaType.APPLICATION_JSON).content(json));
    }
}
