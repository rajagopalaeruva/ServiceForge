package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.serviceforge.data.MockDataStore;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;

import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.emptyOrNullString;
import static org.hamcrest.Matchers.not;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Feature 3, T-6 (Tester): regression and compatibility, written from the spec (AC-16, FR-10, FR-13, NFR-4)
 * and plan sections 2.1 and 2.2 only.
 *
 * Seed (A-1): parts 1..5 = 12, 25, 6, 3, 0 available; jobs 1..3 SCHEDULED.
 * The case of a job closed through the new endpoint is AC-13 and AC-27 (T-5), not here.
 */
@SpringBootTest
@AutoConfigureMockMvc
@DirtiesContext(classMode = DirtiesContext.ClassMode.BEFORE_EACH_TEST_METHOD)
class Feature3CompatibilityHttpTest {

    private static final ObjectMapper JSON = new ObjectMapper();
    private static final int[] SEED = {12, 25, 6, 3, 0};

    @Autowired
    private MockMvc mvc;

    @Autowired
    private MockDataStore store;

    private long newJob(JobStatus status) {
        long id = store.nextJobId();
        store.save(new Job(id, 3L, "F3 compat customer",
                LocalDateTime.of(2033, 5, 5, 9, 0), LocalDateTime.of(2033, 5, 5, 10, 0), status));
        return id;
    }

    private ResultActions reserve(long jobId) throws Exception {
        return mvc.perform(post("/api/jobs/" + jobId + "/reservations")
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"lines\":[{\"partId\":1,\"quantity\":1}]}"));
    }

    private void assertStockIsSeed() throws Exception {
        String json = mvc.perform(get("/api/parts")).andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        Map<Integer, Integer> actual = new LinkedHashMap<>();
        for (JsonNode n : JSON.readTree(json)) {
            actual.put(n.get("id").asInt(), n.get("available").asInt());
        }
        Map<Integer, Integer> expected = new LinkedHashMap<>();
        for (int i = 0; i < SEED.length; i++) {
            expected.put(i + 1, SEED[i]);
        }
        assertEquals(expected, actual, "stock must be unchanged");
    }

    private void assertNoReservations(long jobId) throws Exception {
        String json = mvc.perform(get("/api/jobs/" + jobId + "/reservations")).andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        assertEquals(0, JSON.readTree(json).size(), "no reservations expected for job " + jobId);
    }

    private void assertRejected409(long jobId) throws Exception {
        reserve(jobId).andExpect(status().isConflict())
                .andExpect(jsonPath("$.message", not(emptyOrNullString())));
        assertStockIsSeed();
        assertNoReservations(jobId);
    }

    @Test
    void F3_AC_16_reservationForJobCreatedAsCompletedIsRejectedWith409() throws Exception {
        assertRejected409(newJob(JobStatus.COMPLETED));
    }

    @Test
    void F3_AC_16_reservationForJobCreatedAsCancelledIsRejectedWith409() throws Exception {
        assertRejected409(newJob(JobStatus.CANCELLED));
    }

    @Test
    void F3_NFR_4_featureOneBookingAndListingKeepStatusCodesAndFieldNames() throws Exception {
        Set<String> fields = new TreeSet<>(List.of(
                "id", "technicianId", "customerName", "startTime", "endTime", "status", "slaDeadline", "slaBreached"));
        String booking = "{\"technicianId\":3,\"customerName\":\"Compat Customer\","
                + "\"startTime\":\"2033-06-06T09:00:00\",\"endTime\":\"2033-06-06T10:00:00\"}";

        String created = mvc.perform(post("/api/jobs").contentType(MediaType.APPLICATION_JSON).content(booking))
                .andExpect(status().isCreated())
                .andReturn().getResponse().getContentAsString();
        JsonNode createdNode = JSON.readTree(created);
        assertEquals(fields, fieldNames(createdNode), "POST /api/jobs 201 field names");

        // Overlapping booking: 409 with an ApiError body that has a message
        mvc.perform(post("/api/jobs").contentType(MediaType.APPLICATION_JSON).content(booking))
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.message", not(emptyOrNullString())));

        // Invalid body: 400 with an ApiError that names the field
        mvc.perform(post("/api/jobs").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"technicianId\":3,\"startTime\":\"2033-07-07T09:00:00\","
                                + "\"endTime\":\"2033-07-07T10:00:00\"}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message", containsString("customerName")));

        // Listing: 200 and every element has the same field names
        String listing = mvc.perform(get("/api/technicians/3/jobs")).andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();
        JsonNode arr = JSON.readTree(listing);
        List<Long> ids = new ArrayList<>();
        for (JsonNode n : arr) {
            assertEquals(fields, fieldNames(n), "listing element field names");
            ids.add(n.get("id").asLong());
        }
        assertEquals(true, ids.contains(createdNode.get("id").asLong()), "created job is listed");

        // Unknown technician: 404 with an ApiError
        mvc.perform(get("/api/technicians/9999/jobs")).andExpect(status().isNotFound())
                .andExpect(jsonPath("$.message", not(emptyOrNullString())));
    }

    private static Set<String> fieldNames(JsonNode node) {
        Set<String> out = new TreeSet<>();
        node.fieldNames().forEachRemaining(out::add);
        return out;
    }
}
