package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.test.web.servlet.MockMvc;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;

/**
 * T-7, AC-14 (and EC-9): after the change, each existing rejection (400, 404, 409) on the three job
 * endpoints keeps its status and its {@code ApiError} body ({@code message} only, no job fields, so no
 * SLA fields). The suite totals, the git name-status check and the named passes of the existing classes
 * are recorded in plan section 4; this method is the one tagged test for AC-14. It runs in the full
 * Spring context with no test clock and asserts no breach value.
 */
@SpringBootTest
@AutoConfigureMockMvc
class F4Ac14RegressionRecordHttpTest {

    @Autowired
    private MockMvc mockMvc;

    private final ObjectMapper json = new ObjectMapper();

    private MockHttpServletResponse send(org.springframework.test.web.servlet.RequestBuilder request) throws Exception {
        return mockMvc.perform(request).andReturn().getResponse();
    }

    private static String booking(long technician, String customer, String start, String end) {
        return "{\"technicianId\":" + technician + ",\"customerName\":" + (customer == null ? "\"\"" : "\"" + customer + "\"")
                + ",\"startTime\":\"" + start + "\",\"endTime\":\"" + end + "\"}";
    }

    private void assertApiError(MockHttpServletResponse response, int status, String what) throws Exception {
        assertEquals(status, response.getStatus(), what + " status");
        JsonNode body = json.readTree(response.getContentAsString());
        List<String> names = new ArrayList<>();
        Iterator<String> it = body.fieldNames();
        it.forEachRemaining(names::add);
        assertEquals(List.of("message"), names, what + " ApiError body has only 'message'");
        assertTrue(body.get("message").isTextual() && !body.get("message").asText().isBlank(),
                what + " message is non-blank text");
        assertFalse(body.has("slaDeadline") || body.has("slaBreached"), what + " carries no SLA fields");
    }

    @Test
    void F4_AC_14_existingRejectionsKeepStatusAndApiErrorMessage() throws Exception {
        // 400: invalid booking (blank customer name) and a malformed body
        assertApiError(send(post("/api/jobs").contentType(MediaType.APPLICATION_JSON)
                .content(booking(1, null, "2230-05-05T09:00:00", "2230-05-05T10:00:00"))), 400, "blank customer");
        assertApiError(send(post("/api/jobs").contentType(MediaType.APPLICATION_JSON).content("{not json")),
                400, "malformed booking body");
        // 400: invalid status value
        assertApiError(send(patch("/api/jobs/1/status").contentType(MediaType.APPLICATION_JSON)
                .content("{\"status\":\"NOT_A_STATUS\"}")), 400, "invalid status");

        // 404: unknown technician list, unknown job
        MockHttpServletResponse unknownTech = send(get("/api/technicians/9999/jobs"));
        assertApiError(unknownTech, 404, "unknown technician");
        assertEquals("No technician with id 9999", json.readTree(unknownTech.getContentAsString()).get("message").asText());
        assertApiError(send(patch("/api/jobs/999999/status").contentType(MediaType.APPLICATION_JSON)
                .content("{\"status\":\"COMPLETED\"}")), 404, "unknown job");

        // 409: overlapping booking, and a second status change on a closed job (technician 2, year 2230)
        MockHttpServletResponse first = send(post("/api/jobs").contentType(MediaType.APPLICATION_JSON)
                .content(booking(2, "Ac14 customer", "2230-05-05T09:00:00", "2230-05-05T10:00:00")));
        assertEquals(201, first.getStatus());
        long id = json.readTree(first.getContentAsString()).get("id").asLong();
        assertApiError(send(post("/api/jobs").contentType(MediaType.APPLICATION_JSON)
                .content(booking(2, "Ac14 overlap", "2230-05-05T09:30:00", "2230-05-05T10:30:00"))), 409, "overlap");
        assertEquals(200, send(patch("/api/jobs/" + id + "/status").contentType(MediaType.APPLICATION_JSON)
                .content("{\"status\":\"COMPLETED\"}")).getStatus());
        assertApiError(send(patch("/api/jobs/" + id + "/status").contentType(MediaType.APPLICATION_JSON)
                .content("{\"status\":\"CANCELLED\"}")), 409, "second status change");
    }
}
