package com.serviceforge.controller;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * ADR-017 Confirmation, task T-v7: the order of checks. A bad {@code jobId} is reported before
 * the body is read, whether the body is invalid (a readable object with a bad status) or
 * unreadable (FR-9, first two steps). Written from the spec, ADR-017 and plan 2.1 and 2.2 only.
 */
@SpringBootTest(properties = "serviceforge.test.suite=f3-tv7")
@AutoConfigureMockMvc
class PatchStatusErrorOrderTest extends Feature3HttpSupport {

    @Test
    void ADR017_F3_AC_26_badJobIdWithInvalidStatusNamesJobId() throws Exception {
        int jobsBefore = totalJobs();

        assertBadRequestNaming(patchRaw("abc", "{\"status\": \"DONE\"}"), "jobId", null);

        assertEquals(jobsBefore, totalJobs(), "no job changes");
    }

    @Test
    void ADR017_badJobIdWithMalformedBodyNamesJobId() throws Exception {
        int jobsBefore = totalJobs();

        assertBadRequestNaming(patchRaw("abc", "{\"status\":"), "jobId", null);

        assertEquals(jobsBefore, totalJobs(), "no job changes");
    }
}
