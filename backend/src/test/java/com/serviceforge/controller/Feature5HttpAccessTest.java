package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.serviceforge.model.JobStatus;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;

import java.time.LocalDateTime;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Feature 5, T-7 part 1: no state change and open access (NFR-5 evidence: AC-23, EC-22). */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class Feature5HttpAccessTest extends Feature5HttpSupport {

    private static LocalDateTime day(int year) {
        return LocalDateTime.of(year, 5, 1, 9, 0);
    }

    @Test
    void F5_AC_15_listRequestsLeaveTheStoreUnchanged() throws Exception {
        newJob(3L, "F5 AC15 a", day(2080), JobStatus.COMPLETED);
        newJob(3L, "F5 AC15 b", day(2081), JobStatus.CANCELLED);
        Map<Long, String> before = snapshot();
        assertTrue(!before.isEmpty());
        assertEquals(200, get(null).status());
        assertEquals(200, get("status=COMPLETED&technicianId=3&size=1&page=1").status());
        assertEquals(200, get("sortBy=id&sortDir=desc").status());
        assertEquals(400, get("status=nope").status());
        assertEquals(404, get("technicianId=999").status());
        assertEquals(before, snapshot());
    }

    @Test
    void F5_AC_23_sameStatusAndBodyWithAndWithoutAuthorization() throws Exception {
        newJob(3L, "F5 AC23", day(2082), JobStatus.SCHEDULED);
        Reply plain = get("technicianId=3&size=5");
        Reply authed = get("technicianId=3&size=5", "Bearer changeme");
        assertEquals(200, plain.status());
        assertEquals(200, authed.status());
        assertEquals(plain.body(), authed.body());
    }

    @Test
    void F5_EC_13_rejectedRequestLeavesStoreUnchanged() throws Exception {
        newJob(3L, "F5 EC13", day(2083), JobStatus.COMPLETED);
        Map<Long, String> before = snapshot();
        assertEquals(400, get("status=completed").status());
        assertEquals(400, get("size=101").status());
        assertEquals(400, get("page=-1").status());
        assertEquals(404, get("technicianId=999").status());
        assertEquals(before, snapshot());
    }

    @Test
    void F5_EC_22_requestWithoutCredentialsEqualsRequestWithAuthorization() throws Exception {
        newJob(3L, "F5 EC22", day(2084), JobStatus.COMPLETED);
        Reply plain = get("status=COMPLETED&size=3");
        Reply authed = get("status=COMPLETED&size=3", "Basic changeme");
        assertEquals(plain.status(), authed.status());
        assertEquals(200, plain.status());
        assertEquals(plain.body(), authed.body());
        Reply badPlain = get("size=0");
        Reply badAuthed = get("size=0", "Basic changeme");
        assertEquals(badPlain.status(), badAuthed.status());
        assertEquals(badPlain.body(), badAuthed.body());
        JsonNode j = plain.json();
        assertTrue(j.has("items"));
    }
}
