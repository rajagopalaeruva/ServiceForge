package com.serviceforge.controller;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.context.annotation.Bean;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import jakarta.servlet.http.HttpServletRequest;
import java.util.Arrays;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Feature 6, T-v1 (ADR-021 Decision Outcome): checks, in a full context on a random port (never 8080),
 * what HttpServletRequest.getParameterValues returns for "page=" (AC-9) and a repeated "page" (AC-10).
 * A test-only controller echoes the values; no production code is involved.
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class PagingParameterProbeHttpTest {

    @TestConfiguration
    static class ProbeConfig {
        @Bean
        ProbeController probeController() {
            return new ProbeController();
        }
    }

    @RestController
    static class ProbeController {
        @GetMapping("/test-probe/params")
        Map<String, List<String>> echo(HttpServletRequest request) {
            String[] values = request.getParameterValues("page");
            return Map.of("page", values == null ? List.of("<null>") : Arrays.asList(values));
        }
    }

    @Autowired
    private TestRestTemplate rest;

    @SuppressWarnings("unchecked")
    private List<String> pageValues(String query) {
        Map<String, Object> body = rest.getForObject("/test-probe/params" + query, Map.class);
        return (List<String>) body.get("page");
    }

    @Test
    void AC9_emptyPageValueIsOneEmptyStringNotAbsent() {
        assertEquals(List.of(""), pageValues("?page="));
    }

    @Test
    void AC9_absentPageIsNull() {
        assertEquals(List.of("<null>"), pageValues(""));
    }

    @Test
    void AC10_repeatedPageGivesTwoSeparateEntries() {
        assertEquals(List.of("0", "1"), pageValues("?page=0&page=1"));
    }
}
