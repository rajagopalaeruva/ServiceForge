package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.serviceforge.data.MockDataStore;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.web.server.LocalServerPort;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/**
 * Shared helpers for the independent Feature 5 HTTP tests (no test methods here).
 * Written from the spec, ADR-019 and plan sections 2.1 and 2.2 only. Real HTTP on a random port.
 */
abstract class Feature5HttpSupport {

    @LocalServerPort
    protected int port;

    @Autowired
    protected MockDataStore dataStore;

    protected final ObjectMapper mapper = new ObjectMapper();
    private final HttpClient client = HttpClient.newHttpClient();

    protected record Reply(int status, String body) {
        JsonNode json() {
            try {
                return new ObjectMapper().readTree(body);
            } catch (Exception e) {
                throw new AssertionError("body is not JSON: " + body, e);
            }
        }
    }

    protected Reply get(String query) throws Exception {
        return get(query, null);
    }

    protected Reply get(String query, String authorization) throws Exception {
        URI uri = URI.create("http://localhost:" + port + "/api/jobs" + (query == null || query.isEmpty() ? "" : "?" + query));
        HttpRequest.Builder b = HttpRequest.newBuilder(uri).GET();
        if (authorization != null) {
            b.header("Authorization", authorization);
        }
        HttpResponse<String> r = client.send(b.build(), HttpResponse.BodyHandlers.ofString());
        return new Reply(r.statusCode(), r.body());
    }

    /** Creates a job through the store API (plan 2.2, Data); no null field is ever used. */
    protected long newJob(long technicianId, String customer, LocalDateTime start, JobStatus status) {
        Job job = new Job(dataStore.nextJobId(), technicianId, customer, start, start.plusHours(1), status);
        dataStore.save(job);
        return job.getId();
    }

    /** Copy (not a live view) of id to status of every job in the store. */
    protected Map<Long, String> snapshot() {
        Map<Long, String> copy = new LinkedHashMap<>();
        for (Job j : new ArrayList<>(dataStore.getAllJobs())) {
            if (j != null) {
                copy.put(j.getId(), String.valueOf(j.getStatus()));
            }
        }
        return copy;
    }

    protected List<Job> storeJobs() {
        List<Job> out = new ArrayList<>();
        for (Job j : new ArrayList<>(dataStore.getAllJobs())) {
            if (j != null) {
                out.add(j);
            }
        }
        return out;
    }

    protected List<Long> ids(JsonNode items) {
        List<Long> out = new ArrayList<>();
        for (JsonNode n : items) {
            out.add(n.path("id").asLong());
        }
        return out;
    }

    protected List<Long> storeIds(Long technicianId, JobStatus status) {
        List<Long> out = new ArrayList<>();
        for (Job j : storeJobs()) {
            if ((technicianId == null || Objects.equals(j.getTechnicianId(), technicianId))
                    && (status == null || j.getStatus() == status)) {
                out.add(j.getId());
            }
        }
        out.sort(Long::compare);
        return out;
    }

    /** Walks size=100 pages until page >= totalPages; returns all items in the order received. */
    protected List<JsonNode> walk(String extraQuery) throws Exception {
        List<JsonNode> all = new ArrayList<>();
        int page = 0;
        while (true) {
            Reply r = get("size=100&page=" + page + (extraQuery == null ? "" : "&" + extraQuery));
            if (r.status() != 200) {
                throw new AssertionError("walk got status " + r.status() + ": " + r.body());
            }
            JsonNode j = r.json();
            for (JsonNode n : j.path("items")) {
                all.add(n);
            }
            page++;
            if (page >= j.path("totalPages").asInt()) {
                return all;
            }
        }
    }
}
