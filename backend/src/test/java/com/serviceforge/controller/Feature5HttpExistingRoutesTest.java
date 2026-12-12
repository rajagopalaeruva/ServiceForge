package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Feature 5, T-9: existing routes are unchanged, also after sorted requests (AC-16, AC-17, AC-18,
 * AC-36, EC-14, EC-35). Real HTTP, random port. Each method uses its own technician or far-future
 * year so that no booking window overlaps another test's window (plan RV-65). No job with a null
 * field is created.
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class Feature5HttpExistingRoutesTest extends Feature5HttpSupport {

    private final HttpClient http = HttpClient.newHttpClient();

    private Reply send(String method, String path, String jsonBody) throws Exception {
        HttpRequest.Builder b = HttpRequest.newBuilder(URI.create("http://localhost:" + port + path));
        HttpRequest.BodyPublisher body = jsonBody == null
                ? HttpRequest.BodyPublishers.noBody()
                : HttpRequest.BodyPublishers.ofString(jsonBody);
        b.method(method, body);
        if (jsonBody != null) {
            b.header("Content-Type", "application/json");
        }
        HttpResponse<String> r = http.send(b.build(), HttpResponse.BodyHandlers.ofString());
        return new Reply(r.statusCode(), r.body());
    }

    private Reply technicianJobs(long technicianId) throws Exception {
        return send("GET", "/api/technicians/" + technicianId + "/jobs", null);
    }

    // ------------------------------------------------------------------ AC-16

    @Test
    void F5_AC_16_technicianJobsIsAJsonArrayInStoredOrder() throws Exception {
        LocalDateTime base = LocalDateTime.of(2098, 5, 4, 9, 0);
        // Created in this order; later start first, so an implementation that sorts would differ.
        long first = newJob(3L, "F5 AC16 Zulu", base.plusHours(5), JobStatus.SCHEDULED);
        long second = newJob(3L, "F5 AC16 Alpha", base, JobStatus.SCHEDULED);

        List<Long> expected = new ArrayList<>();
        for (Job j : storeJobs()) {
            if (Long.valueOf(3L).equals(j.getTechnicianId())) {
                expected.add(j.getId());
            }
        }

        Reply r = technicianJobs(3L);
        assertEquals(200, r.status());
        JsonNode body = r.json();
        assertTrue(body.isArray(), "body must be a JSON array, was: " + body.getNodeType());
        assertEquals(expected, ids(body), "order must equal the order jobs are held for the technician");
        assertTrue(expected.indexOf(first) < expected.indexOf(second));
        for (JsonNode n : body) {
            assertEquals(3L, n.path("technicianId").asLong());
            assertTrue(n.has("customerName") && n.has("startTime") && n.has("endTime") && n.has("status"));
        }
    }

    // ------------------------------------------------------------------ AC-17, EC-14

    @Test
    void F5_AC_17_unknownTechnicianGives404WithExistingMessage() throws Exception {
        Reply r = technicianJobs(99999L);
        assertEquals(404, r.status());
        assertEquals("No technician with id 99999", r.json().path("message").asText());
    }

    @Test
    void F5_EC_14_unknownTechnicianOnOldRouteIsUnchanged404() throws Exception {
        Reply r = technicianJobs(424242L);
        assertEquals(404, r.status());
        assertEquals("No technician with id 424242", r.json().path("message").asText());
    }

    // ------------------------------------------------------------------ AC-18

    @Test
    void F5_AC_18_postKeepsStatusAndBodyAndCreatedJobAppearsInList() throws Exception {
        String payload = "{\"technicianId\":3,\"customerName\":\"F5 AC18 Post\","
                + "\"startTime\":\"2099-02-02T09:00:00\",\"endTime\":\"2099-02-02T10:00:00\"}";
        Reply created = send("POST", "/api/jobs", payload);
        assertEquals(201, created.status(), created.body());
        JsonNode job = created.json();
        long id = job.path("id").asLong();
        assertTrue(id > 0);
        assertEquals(3L, job.path("technicianId").asLong());
        assertEquals("F5 AC18 Post", job.path("customerName").asText());
        assertEquals("SCHEDULED", job.path("status").asText());
        assertTrue(job.has("startTime") && job.has("endTime"));

        // Same window again: unchanged 409 with an ApiError body.
        Reply overlap = send("POST", "/api/jobs", payload);
        assertEquals(409, overlap.status(), overlap.body());
        assertTrue(overlap.json().has("message"));

        // Unknown technician: unchanged 404 with an ApiError body.
        Reply unknown = send("POST", "/api/jobs", "{\"technicianId\":99999,\"customerName\":\"F5 AC18 X\","
                + "\"startTime\":\"2099-03-03T09:00:00\",\"endTime\":\"2099-03-03T10:00:00\"}");
        assertEquals(404, unknown.status(), unknown.body());
        assertTrue(unknown.json().has("message"));

        // Blank customer name: unchanged 400 with an ApiError body.
        Reply invalid = send("POST", "/api/jobs", "{\"technicianId\":3,\"customerName\":\"\","
                + "\"startTime\":\"2099-04-04T09:00:00\",\"endTime\":\"2099-04-04T10:00:00\"}");
        assertEquals(400, invalid.status(), invalid.body());
        assertTrue(invalid.json().has("message"));

        // The created job appears in GET /api/jobs.
        List<Long> walked = new ArrayList<>();
        for (JsonNode n : walk(null)) {
            walked.add(n.path("id").asLong());
        }
        assertTrue(walked.contains(id), "created job " + id + " must appear in GET /api/jobs");
    }

    @Test
    void F5_AC_18_patchStatusKeepsStatusCodesAndBodies() throws Exception {
        long completedId = newJob(3L, "F5 AC18 Patch A", LocalDateTime.of(2096, 6, 1, 9, 0), JobStatus.SCHEDULED);
        Reply done = send("PATCH", "/api/jobs/" + completedId + "/status", "{\"status\":\"COMPLETED\"}");
        assertEquals(200, done.status(), done.body());
        assertEquals(completedId, done.json().path("id").asLong());
        assertEquals(3L, done.json().path("technicianId").asLong());
        assertEquals("COMPLETED", done.json().path("status").asText());

        long cancelledId = newJob(3L, "F5 AC18 Patch B", LocalDateTime.of(2097, 6, 1, 9, 0), JobStatus.SCHEDULED);
        Reply cancelled = send("PATCH", "/api/jobs/" + cancelledId + "/status", "{\"status\":\"CANCELLED\"}");
        assertEquals(200, cancelled.status(), cancelled.body());
        assertEquals("CANCELLED", cancelled.json().path("status").asText());

        Reply unknown = send("PATCH", "/api/jobs/987654321/status", "{\"status\":\"COMPLETED\"}");
        assertEquals(404, unknown.status(), unknown.body());
        assertTrue(unknown.json().has("message"));

        long invalidId = newJob(3L, "F5 AC18 Patch C", LocalDateTime.of(2095, 6, 1, 9, 0), JobStatus.SCHEDULED);
        Reply invalid = send("PATCH", "/api/jobs/" + invalidId + "/status", "{\"status\":\"SCHEDULED\"}");
        assertEquals(400, invalid.status(), invalid.body());
        assertTrue(invalid.json().has("message"));
    }

    // ------------------------------------------------------------------ AC-36, EC-35 (spec RV-45)

    /**
     * Creates jobs so that technician 1 and technician 2 each hold at least 2 jobs whose customerName
     * and startTime order differs from the id order: technician 1 ascending with id (a descending sort
     * reverses it), technician 2 descending with id (an ascending sort reverses it). Statuses differ too.
     */
    private void createReversedData(int year) {
        LocalDateTime day = LocalDateTime.of(year, 3, 1, 9, 0);
        newJob(1L, "F5 Alpha " + year, day, JobStatus.SCHEDULED);
        newJob(1L, "F5 Zulu " + year, day.plusHours(4), JobStatus.COMPLETED);
        newJob(2L, "F5 Zulu " + year, day.plusHours(4), JobStatus.CANCELLED);
        newJob(2L, "F5 Alpha " + year, day, JobStatus.SCHEDULED);
    }

    private List<Long> walkIds() throws Exception {
        List<Long> out = new ArrayList<>();
        for (JsonNode n : walk(null)) {
            out.add(n.path("id").asLong());
        }
        return out;
    }

    @Test
    void F5_AC_36_existingRoutesKeepOrderAfterSortedRequests() throws Exception {
        createReversedData(2093);

        // Copies (strings and a new list), not live views, taken before any sorted request.
        Reply techOneBefore = technicianJobs(1L);
        Reply techTwoBefore = technicianJobs(2L);
        assertEquals(200, techOneBefore.status());
        assertEquals(200, techTwoBefore.status());
        String techOneCopy = techOneBefore.body();
        String techTwoCopy = techTwoBefore.body();
        JsonNode techOneNodes = techOneBefore.json().deepCopy();
        JsonNode techTwoNodes = techTwoBefore.json().deepCopy();
        assertTrue(techOneNodes.size() >= 2 && techTwoNodes.size() >= 2);
        List<Long> walkBefore = new ArrayList<>(walkIds());

        for (String query : List.of("sortBy=customerName&sortDir=desc",
                "sortBy=startTime&sortDir=desc", "sortBy=status")) {
            Reply sorted = get("size=100&" + query);
            assertEquals(200, sorted.status(), query + ": " + sorted.body());
        }

        Reply techOneAfter = technicianJobs(1L);
        Reply techTwoAfter = technicianJobs(2L);
        assertEquals(200, techOneAfter.status());
        assertEquals(200, techTwoAfter.status());
        assertEquals(techOneNodes, techOneAfter.json(), "technician 1 body (items and order) changed");
        assertEquals(techTwoNodes, techTwoAfter.json(), "technician 2 body (items and order) changed");
        assertEquals(techOneCopy, techOneAfter.body(), "technician 1 raw body changed");
        assertEquals(techTwoCopy, techTwoAfter.body(), "technician 2 raw body changed");
        assertEquals(walkBefore, walkIds(), "unsorted GET /api/jobs walk order changed");
        assertFalse(walkBefore.isEmpty());
    }

    @Test
    void F5_EC_35_sortedRequestThenOldRouteAndUnsortedListKeepRecordedOrder() throws Exception {
        createReversedData(2094);

        String techOneCopy = technicianJobs(1L).body();
        String techTwoCopy = technicianJobs(2L).body();
        List<Long> walkBefore = new ArrayList<>(walkIds());

        Reply sorted = get("size=100&sortBy=customerName&sortDir=desc");
        assertEquals(200, sorted.status(), sorted.body());

        assertEquals(techOneCopy, technicianJobs(1L).body(), "technician 1 response order changed");
        assertEquals(techTwoCopy, technicianJobs(2L).body(), "technician 2 response order changed");
        assertEquals(walkBefore, walkIds(), "unsorted GET /api/jobs response order changed");
    }
}
