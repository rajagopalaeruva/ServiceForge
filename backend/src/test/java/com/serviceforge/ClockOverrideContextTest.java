package com.serviceforge;

import static org.junit.jupiter.api.Assertions.assertSame;

import java.time.Clock;
import java.time.Instant;
import java.time.ZoneId;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.context.annotation.Primary;

/** T-vclock (ADR-026 DR-3): a differently named @Primary test Clock replaces the production one. */
@SpringBootTest
@Import(ClockOverrideContextTest.FixedClockConfig.class)
class ClockOverrideContextTest {

    static final Clock FIXED = Clock.fixed(Instant.parse("2026-12-17T10:00:00Z"), ZoneId.systemDefault());

    @TestConfiguration
    static class FixedClockConfig {
        @Bean
        @Primary
        Clock fixedTestClock() {
            return FIXED;
        }
    }

    @Autowired
    Clock clock;

    @Test
    void F4_NFR_1_ClockOverride() {
        assertSame(FIXED, clock);
    }
}
