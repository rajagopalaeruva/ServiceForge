package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.serviceforge.data.MockDataStore;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Callable;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;

/**
 * Shared helpers for the independent Feature 3 HTTP tests (no test methods here).
 * Written from the spec, ADR-016, ADR-017 and plan sections 2.1 and 2.2 only.
 *
 * Contract used (plan 2.1): PATCH /api/jobs/{jobId}/status with a raw JSON body.
 * Read-back: job state through GET /api/technicians/{id}/jobs, reservations through
 * GET /api/jobs/{jobId}/reservations, stock through GET /api/parts.
 * Seed (A-1): parts 1..5 = 12, 25, 6, 3, 0. Technician 3 has no seeded jobs; the helpers
 * create their jobs there unless a test says otherwise.
 */
abstract class Feature3HttpSupport {

    static final long TECH = 3L;
    static final int[] PART_IDS = {1, 2, 3, 4, 5};
    static final int[] SEED = {12, 25, 6, 3, 0};
    static final String MALFORMED = "Malformed request body";

    @Autowired
    protected MockMvc mockMvc;

    @Autowired
    protected MockDataStore dataStore;

    protected final ObjectMapper mapper = new ObjectMapper();

    // ---------------------------------------------------------------- jobs

    /** Creates a job through the existing store API, in any status (plan 2.2, Other jobs). */
    protected long newJob(long technicianId, LocalDateTime start, LocalDateTime end, JobStatus status) {
        Job job = new Job(dataStore.nextJobId(), technicianId, "F3 customer", start, end, status);
        dataStore.save(job);
        return job.getId();
    }

    /** A job on technician 3 on a far-future day, one hour long. */
    protected long newJob(JobStatus status) {
        return newJob(TECH, LocalDateTime.of(2032, 1, 4, 10, 0), LocalDateTime.of(2032, 1, 4, 11, 0), status);
    }

    protected JsonNode listing(long technicianId) throws Exception {
        String content = mockMvc.perform(get("/api/technicians/" + technicianId + "/jobs"))
                .andReturn().getResponse().getContentAsString();
        return mapper.readTree(content).get("items");
    }

    protected JsonNode jobFromListing(long technicianId, long jobId) throws Exception {
        String content = mockMvc.perform(get("/api/technicians/" + technicianId + "/jobs?size=100"))
                .andReturn().getResponse().getContentAsString();
        for (JsonNode n : mapper.readTree(content).get("items")) {
            if (n.path("id").asLong() == jobId) {
                return n;
            }
        }
        throw new AssertionError("job " + jobId + " not in the listing of technician " + technicianId);
    }

    protected String statusOf(long technicianId, long jobId) throws Exception {
        return jobFromListing(technicianId, jobId).path("status").asText();
    }

    protected int totalJobs() throws Exception {
        int total = 0;
        for (long t = 1; t <= 3; t++) {
            total += mapper.readTree(mockMvc.perform(get("/api/technicians/" + t + "/jobs"))
                    .andReturn().getResponse().getContentAsString()).get("totalItems").asInt();
        }
        return total;
    }

    // ---------------------------------------------------------------- PATCH

    protected MvcResult patchRaw(String jobIdText, String json) throws Exception {
        return mockMvc.perform(patch("/api/jobs/" + jobIdText + "/status")
                .contentType(MediaType.APPLICATION_JSON).content(json)).andReturn();
    }

    protected MvcResult patchStatus(long jobId, String target) throws Exception {
        return patchRaw(String.valueOf(jobId), "{\"status\": \"" + target + "\"}");
    }

    protected static int code(MvcResult r) {
        return r.getResponse().getStatus();
    }

    protected JsonNode body(MvcResult r) throws Exception {
        return mapper.readTree(r.getResponse().getContentAsString());
    }

    protected String message(MvcResult r) throws Exception {
        return body(r).path("message").asText();
    }

    // ---------------------------------------------------------------- assertions on errors

    /** Asserts an ApiError with the given status, a non-empty message with no internals (NFR-1). */
    protected String assertApiError(MvcResult r, int expectedStatus) throws Exception {
        assertEquals(expectedStatus, code(r), "status; body: " + r.getResponse().getContentAsString());
        String message = message(r);
        assertFalse(message.isBlank(), "ApiError message must not be empty");
        assertNoInternals(message);
        return message;
    }

    protected void assertNoInternals(String message) {
        for (String bad : new String[]{"Exception", "com.serviceforge", "org.springframework",
                "com.fasterxml", "java.", "\tat ", "\n\tat"}) {
            assertFalse(message.contains(bad), "message leaks internals (" + bad + "): " + message);
        }
    }

    /** 400 that names the given field or parameter and does not echo the rejected value. */
    protected void assertBadRequestNaming(MvcResult r, String name, String rejectedValueOrNull) throws Exception {
        String message = assertApiError(r, 400);
        assertTrue(message.contains(name), "message should name '" + name + "' but was: " + message);
        if (rejectedValueOrNull != null) {
            assertFalse(message.contains(rejectedValueOrNull),
                    "message must not echo the rejected value '" + rejectedValueOrNull + "': " + message);
        }
    }

    /** 400 with exactly the shared "Malformed request body" message. */
    protected void assertMalformed(MvcResult r) throws Exception {
        String message = assertApiError(r, 400);
        assertEquals(MALFORMED, message);
    }

    // ---------------------------------------------------------------- parts

    protected static String reserveBody(int partId, int quantity) {
        return "{\"lines\":[{\"partId\":" + partId + ",\"quantity\":" + quantity + "}]}";
    }

    protected MvcResult reserve(long jobId, int partId, int quantity) throws Exception {
        return mockMvc.perform(post("/api/jobs/" + jobId + "/reservations")
                .contentType(MediaType.APPLICATION_JSON).content(reserveBody(partId, quantity))).andReturn();
    }

    protected Map<Integer, Integer> stock() throws Exception {
        String content = mockMvc.perform(get("/api/parts")).andReturn().getResponse().getContentAsString();
        Map<Integer, Integer> result = new HashMap<>();
        for (JsonNode n : mapper.readTree(content)) {
            result.put(n.get("id").asInt(), n.get("available").asInt());
        }
        return result;
    }

    protected Map<Integer, Integer> reservations(long jobId) throws Exception {
        MvcResult r = mockMvc.perform(get("/api/jobs/" + jobId + "/reservations")).andReturn();
        assertEquals(200, code(r), "GET reservations");
        Map<Integer, Integer> result = new HashMap<>();
        for (JsonNode n : mapper.readTree(r.getResponse().getContentAsString())) {
            result.put(n.get("partId").asInt(), n.get("quantity").asInt());
        }
        return result;
    }

    protected void assertSeedStock() throws Exception {
        Map<Integer, Integer> s = stock();
        for (int i = 0; i < PART_IDS.length; i++) {
            assertEquals(SEED[i], s.get(PART_IDS[i]), "available quantity of part " + PART_IDS[i]);
        }
    }

    // ---------------------------------------------------------------- concurrency

    /** Runs the callables released together by a latch; returns their results in order. */
    protected <T> List<T> raceAll(List<Callable<T>> tasks) throws Exception {
        ExecutorService pool = Executors.newFixedThreadPool(tasks.size());
        try {
            CountDownLatch ready = new CountDownLatch(tasks.size());
            CountDownLatch go = new CountDownLatch(1);
            List<Future<T>> futures = new ArrayList<>();
            for (Callable<T> task : tasks) {
                futures.add(pool.submit(() -> {
                    ready.countDown();
                    go.await();
                    return task.call();
                }));
            }
            assertTrue(ready.await(10, TimeUnit.SECONDS), "threads did not become ready");
            go.countDown();
            List<T> results = new ArrayList<>();
            for (Future<T> f : futures) {
                results.add(f.get(30, TimeUnit.SECONDS));
            }
            return results;
        } finally {
            pool.shutdownNow();
        }
    }
}
