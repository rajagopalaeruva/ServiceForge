package com.serviceforge.feature4;

import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Primary;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;

/**
 * Test-owned clock for the Feature 4 part 2 HTTP tests (ADR-018 rules 6 and 7).
 * Brought in with {@code @Import} on the test class only; never scanned, never shared.
 * The bean name differs from the production clock bean and the bean is {@code @Primary}.
 */
@TestConfiguration
public class F4SlaPart2TestClock {

    @Bean(name = "f4SlaPart2MutableTestClock")
    @Primary
    public Mutable f4SlaPart2MutableTestClock() {
        return new Mutable(LocalDateTime.of(2039, 1, 1, 0, 0));
    }

    /** A clock whose current local date-time (JVM default zone) is set by the test. */
    public static class Mutable extends Clock {
        private volatile Instant instant;
        private final ZoneId zone = ZoneId.systemDefault();

        public Mutable(LocalDateTime initial) {
            set(initial);
        }

        public void set(LocalDateTime local) {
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
}
