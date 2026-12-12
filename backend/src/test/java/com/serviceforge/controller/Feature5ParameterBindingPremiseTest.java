package com.serviceforge.controller;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.http.ResponseEntity;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * Feature 5, T-v1: premise tests for ADR-018 (Confirmation, premise tests). Real HTTP to the full context on a
 * random port, with a test-local probe controller mapped only under /probe/f5-premise/. Percent-encoded input is
 * sent as a URI, not through MockMvc param(...) (ADR-018 DR-10). Each method asserts the value the ADR states;
 * the observed values are printed with the prefix "T-v1 OBSERVED".
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Import(Feature5ParameterBindingPremiseTest.ProbeConfig.class)
class Feature5ParameterBindingPremiseTest {

    @RestController
    static class Probe {
        @GetMapping("/probe/f5-premise/typed")
        ResponseEntity<Map<String, Object>> typed(@RequestParam(required = false) Long l,
                                                  @RequestParam(required = false) Integer i) {
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("l", l);
            body.put("i", i);
            return ResponseEntity.ok(body);
        }

        @GetMapping("/probe/f5-premise/raw")
        ResponseEntity<Map<String, List<String>>> raw(@RequestParam MultiValueMap<String, String> all) {
            return ResponseEntity.ok(new LinkedHashMap<>(all));
        }
    }

    @TestConfiguration
    static class ProbeConfig {
        @Bean
        Probe f5PremiseProbe() {
            return new Probe();
        }
    }

    private static final ObjectMapper JSON = new ObjectMapper();

    @LocalServerPort
    private int port;

    private final HttpClient client = HttpClient.newHttpClient();

    private JsonNode call(String pathAndRawQuery) throws Exception {
        URI uri = URI.create("http://localhost:" + port + pathAndRawQuery);
        HttpResponse<String> response = client.send(HttpRequest.newBuilder(uri).GET().build(),
                HttpResponse.BodyHandlers.ofString());
        System.out.println("T-v1 OBSERVED " + pathAndRawQuery + " -> " + response.statusCode() + " "
                + response.body());
        assertTrue(pathAndRawQuery.startsWith("/probe/f5-premise/"), "probe path only");
        assertEquals(200, response.statusCode(), pathAndRawQuery);
        return JSON.readTree(response.body());
    }

    @Test
    void ADR018_defaultNumberBindingAcceptsPlusPaddingHexAndLeadingZeros() throws Exception {
        JsonNode plus = call("/probe/f5-premise/typed?l=%2B1&i=%2B1");
        JsonNode padded = call("/probe/f5-premise/typed?l=%201&i=1%20");
        JsonNode hex = call("/probe/f5-premise/typed?l=0x10&i=0x10");
        JsonNode zeros = call("/probe/f5-premise/typed?l=010&i=010");
        assertAll(
                () -> assertEquals(1, plus.get("l").asLong(), "+1 as Long"),
                () -> assertEquals(1, plus.get("i").asInt(), "+1 as Integer"),
                () -> assertEquals(1, padded.get("l").asLong(), "' 1' as Long"),
                () -> assertEquals(1, padded.get("i").asInt(), "'1 ' as Integer"),
                () -> assertEquals(16, hex.get("l").asLong(), "0x10 as Long"),
                () -> assertEquals(16, hex.get("i").asInt(), "0x10 as Integer"),
                () -> assertEquals(10, zeros.get("l").asLong(), "010 as Long (decimal 10, not octal 8)"),
                () -> assertEquals(10, zeros.get("i").asInt(), "010 as Integer (decimal 10, not octal 8)"));
    }

    @Test
    void ADR018_emptyNumericParameterArrivesAsNull() throws Exception {
        JsonNode empty = call("/probe/f5-premise/typed?l=&i=");
        assertAll(
                () -> assertTrue(empty.get("l").isNull(), "l= arrives as null"),
                () -> assertTrue(empty.get("i").isNull(), "i= arrives as null"));
    }

    @Test
    void ADR018_repeatedScalarParameterTakesFirstValue() throws Exception {
        JsonNode repeated = call("/probe/f5-premise/typed?i=0&i=1&l=7&l=8");
        assertAll(
                () -> assertEquals(0, repeated.get("i").asInt(), "i=0&i=1 gives the first value"),
                () -> assertEquals(7, repeated.get("l").asLong(), "l=7&l=8 gives the first value"));
    }

    @Test
    void ADR018_rawParameterMapKeepsEmptyAndRepeatedValues() throws Exception {
        JsonNode empty = call("/probe/f5-premise/raw?status=");
        JsonNode bare = call("/probe/f5-premise/raw?status");
        JsonNode repeated = call("/probe/f5-premise/raw?size=5&size=6");
        assertAll(
                () -> assertTrue(empty.has("status"), "status= is present"),
                () -> assertEquals(1, empty.get("status").size(), "status= has one value"),
                () -> assertEquals("", empty.get("status").get(0).asText(), "status= is one empty string"),
                () -> assertTrue(bare.has("status"), "bare status is present"),
                () -> assertTrue(bare.get("status").size() <= 1, "bare status has one empty value or none"),
                () -> assertTrue(bare.get("status").size() == 0 || bare.get("status").get(0).asText().isEmpty(),
                        "bare status value is empty"),
                () -> assertEquals(2, repeated.get("size").size(), "size=5&size=6 has two values"),
                () -> assertEquals("5", repeated.get("size").get(0).asText()),
                () -> assertEquals("6", repeated.get("size").get(1).asText()));
    }

    @Test
    void ADR018_percentEncodedPaddingArrivesDecoded() throws Exception {
        JsonNode leading = call("/probe/f5-premise/raw?v=%201");
        JsonNode trailing = call("/probe/f5-premise/raw?v=1%20");
        JsonNode plusSign = call("/probe/f5-premise/raw?v=+1");
        JsonNode encodedPlus = call("/probe/f5-premise/raw?v=%2B1");
        JsonNode sort = call("/probe/f5-premise/raw?sortBy=%20id&sortDir=%20asc");
        assertAll(
                () -> assertEquals(" 1", leading.get("v").get(0).asText(), "%201"),
                () -> assertEquals("1 ", trailing.get("v").get(0).asText(), "1%20"),
                () -> assertEquals(" 1", plusSign.get("v").get(0).asText(), "+1 literal"),
                () -> assertEquals("+1", encodedPlus.get("v").get(0).asText(), "%2B1"),
                () -> assertEquals(" id", sort.get("sortBy").get(0).asText(), "sortBy=%20id"),
                () -> assertEquals(" asc", sort.get("sortDir").get(0).asText(), "sortDir=%20asc"));
    }
}