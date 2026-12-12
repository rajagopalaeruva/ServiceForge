package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.serviceforge.service.JobSlaMapper;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Primary;
import org.springframework.http.MediaType;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.test.web.servlet.MockMvc;

import java.lang.reflect.Constructor;
import java.time.Clock;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.util.Arrays;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;

/**
 * T-v4 (b), (c), (d), ADR-018 DR-3, DR-16, rules 4 and 7. A test-owned {@code @Primary} Clock (bean name
 * different from the production one, nested {@code @TestConfiguration}, never shared) replaces the
 * production clock. The tests show each of the three controllers got the mapper that holds the test clock,
 * not the one the kept constructor builds from the system clock. Every method uses its own technician
 * and its own far-future year, because the context's in-memory store is shared by the methods.
 */
@SpringBootTest
@AutoConfigureMockMvc
class Adr018WiringTestClockHttpTest {

    @TestConfiguration
    static class ClockConfiguration {
        @Bean(name = "adr018WiringTestClock")
        @Primary
        MutableClock adr018WiringTestClock() {
            return new MutableClock();
        }
    }

    static class MutableClock extends Clock {
        private final ZoneId zone = ZoneId.systemDefault();
        private volatile Instant instant = Instant.EPOCH;

        void set(LocalDateTime local) {
            this.instant = local.atZone(zone).toInstant();
        }

        @Override
        public ZoneId getZone() {
            return zone;
        }

        @Override
        public Clock withZone(ZoneId z) {
            return Clock.fixed(instant, z);
        }

        @Override
        public Instant instant() {
            return instant;
        }
    }

    @Autowired
    private MockMvc mockMvc;
    @Autowired
    private MutableClock clock;
    @Autowired
    private JobSlaMapper mapperBean;
    @Autowired
    private TechnicianController technicianController;
    @Autowired
    private JobController jobController;
    @Autowired
    private JobStatusController jobStatusController;

    private final ObjectMapper json = new ObjectMapper();

    @BeforeEach
    void resetClock() {
        clock.set(LocalDateTime.of(2000, 1, 1, 0, 0));
    }

    private JsonNode book(long technician, LocalDateTime start) throws Exception {
        String body = "{\"technicianId\":" + technician + ",\"customerName\":\"Adr018 wiring\""
                + ",\"startTime\":\"" + start + "\",\"endTime\":\"" + start.plusHours(1) + "\"}";
        var response = mockMvc.perform(post("/api/jobs").contentType(MediaType.APPLICATION_JSON).content(body))
                .andReturn().getResponse();
        assertEquals(201, response.getStatus(), response.getContentAsString());
        return json.readTree(response.getContentAsString());
    }

    private JsonNode listEntry(long technician, long jobId) throws Exception {
        String content = mockMvc.perform(get("/api/technicians/" + technician + "/jobs"))
                .andReturn().getResponse().getContentAsString();
        for (JsonNode n : json.readTree(content)) {
            if (n.path("id").asLong() == jobId) {
                return n;
            }
        }
        throw new AssertionError("job " + jobId + " missing from the list of technician " + technician);
    }

    // ---------------------------------------------------------------- (b) list endpoint

    @Test
    void ADR018_DR3_listEndpointBreachFollowsTheTestClock() throws Exception {
        LocalDateTime start = LocalDateTime.of(2220, 3, 1, 9, 0);
        JsonNode booked = book(1, start);
        long id = booked.get("id").asLong();
        LocalDateTime deadline = start.plusHours(4);

        clock.set(deadline.minusSeconds(1));
        assertFalse(listEntry(1, id).get("slaBreached").asBoolean(), "D - 1 s");
        clock.set(deadline);
        assertFalse(listEntry(1, id).get("slaBreached").asBoolean(), "D exactly");
        clock.set(deadline.plusSeconds(1));
        assertTrue(listEntry(1, id).get("slaBreached").asBoolean(), "D + 1 s");
    }

    // ---------------------------------------------------------------- (c) POST and PATCH

    @Test
    void ADR018_DR3_postBodyBreachFollowsTheTestClock() throws Exception {
        LocalDateTime startLate = LocalDateTime.of(2221, 3, 1, 9, 0);
        clock.set(startLate.plusHours(4).plusSeconds(1));
        JsonNode late = book(2, startLate);
        assertTrue(late.get("slaBreached").asBoolean(), "POST with the clock at D + 1 s");

        LocalDateTime startEqual = LocalDateTime.of(2222, 3, 1, 9, 0);
        clock.set(startEqual.plusHours(4));
        JsonNode equal = book(3, startEqual);
        assertFalse(equal.get("slaBreached").asBoolean(), "POST with the clock at D exactly");
    }

    @Test
    void ADR018_DR3_patchReturns200WithSlaFieldsAndTheControllerHoldsTheContextMapper() throws Exception {
        LocalDateTime start = LocalDateTime.of(2223, 3, 1, 9, 0);
        long id = book(1, start).get("id").asLong();
        clock.set(start.plusHours(4).plusDays(30));

        var response = mockMvc.perform(patch("/api/jobs/" + id + "/status")
                .contentType(MediaType.APPLICATION_JSON).content("{\"status\":\"COMPLETED\"}"))
                .andReturn().getResponse();

        assertEquals(200, response.getStatus());
        JsonNode body = json.readTree(response.getContentAsString());
        assertEquals(start.plusHours(4), LocalDateTime.parse(body.get("slaDeadline").asText()));
        // A closed job is never breached, so the flag cannot show which clock the mapper holds.
        // The wiring is therefore asserted on the mapper instance each controller holds (below).
        assertFalse(body.get("slaBreached").asBoolean());
    }

    @Test
    void ADR018_DR16_eachControllerHoldsTheMapperBeanThatReadsTheTestClock() {
        assertSame(mapperBean, ReflectionTestUtils.getField(technicianController, "slaMapper"));
        assertSame(mapperBean, ReflectionTestUtils.getField(jobController, "slaMapper"));
        assertSame(mapperBean, ReflectionTestUtils.getField(jobStatusController, "slaMapper"));
        assertSame(clock, ReflectionTestUtils.getField(mapperBean, "clock"),
                "the mapper bean holds the test clock, not the production one");
    }

    // ---------------------------------------------------------------- (d) one @Autowired constructor

    @Test
    void ADR018_DR3_eachControllerClassHasExactlyOneAutowiredConstructor() {
        for (Class<?> type : new Class<?>[] {TechnicianController.class, JobController.class,
                JobStatusController.class}) {
            long autowired = Arrays.stream(type.getDeclaredConstructors())
                    .filter(c -> c.isAnnotationPresent(Autowired.class))
                    .count();
            assertEquals(1, autowired, type.getSimpleName() + " @Autowired constructors");
            assertEquals(2, type.getDeclaredConstructors().length, type.getSimpleName() + " constructors");
            Constructor<?> kept = Arrays.stream(type.getDeclaredConstructors())
                    .filter(c -> c.getParameterCount() == 1).findFirst().orElseThrow();
            assertFalse(kept.isAnnotationPresent(Autowired.class), "the one-argument constructor is not annotated");
        }
    }
}
