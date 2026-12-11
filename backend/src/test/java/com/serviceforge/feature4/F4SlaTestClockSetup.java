package com.serviceforge.feature4;

import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Primary;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;

/**
 * Test-owned clock for the independent Feature 4 HTTP tests (ADR-018 rules 6 and 7).
 * Brought in with {@code @Import} on the test class only; it is a {@code @TestConfiguration}, so
 * component scan never picks it up and the Feature 1 to 3 suites keep the production clock.
 * The bean name differs from any production clock bean name, and it is {@code @Primary}.
 */
@TestConfiguration
public class F4SlaTestClockSetup {

    @Bean(name = "f4SlaMutableTestClock")
    @Primary
    public F4SlaMutableClock f4SlaMutableTestClock() {
        return new F4SlaMutableClock();
    }

    /** A clock whose local date-time (JVM default zone) a test sets directly. */
    public static class F4SlaMutableClock extends Clock {
        private final ZoneId zone = ZoneId.systemDefault();
        private volatile LocalDateTime now = LocalDateTime.of(2000, 1, 1, 0, 0, 0);

        public void setNow(LocalDateTime localNow) {
            this.now = localNow;
        }

        @Override
        public ZoneId getZone() {
            return zone;
        }

        @Override
        public Clock withZone(ZoneId newZone) {
            return Clock.fixed(instant(), newZone);
        }

        @Override
        public Instant instant() {
            return now.atZone(zone).toInstant();
        }
    }
}
