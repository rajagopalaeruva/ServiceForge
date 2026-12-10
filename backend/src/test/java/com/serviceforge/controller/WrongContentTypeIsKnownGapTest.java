package com.serviceforge.controller;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.beans.factory.annotation.Autowired;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;

/**
 * ADR-017 Confirmation, task T-v8: characterisation of known gap G-7. A request that has a body
 * and a wrong Content-Type (here form encoding, what {@code curl -d} sends) gets the framework's
 * 415, not an ApiError. The test asserts the status only. It does not cover a request with no
 * body, which is a 400 under the spec's rule for unreadable bodies and is tested elsewhere.
 * If a later change makes this status differ, that change is noticed here and reported, and
 * this test is not edited to hide it.
 */
@SpringBootTest(properties = "serviceforge.test.suite=f3-tv8")
@AutoConfigureMockMvc
class WrongContentTypeIsKnownGapTest {

    @Autowired
    private MockMvc mockMvc;

    @Test
    void ADR017_formEncodedBodyOnPatchStatusGets415() throws Exception {
        int status = mockMvc.perform(patch("/api/jobs/1/status")
                        .contentType(MediaType.APPLICATION_FORM_URLENCODED)
                        .content("status=COMPLETED"))
                .andReturn().getResponse().getStatus();

        assertEquals(415, status);
    }
}
