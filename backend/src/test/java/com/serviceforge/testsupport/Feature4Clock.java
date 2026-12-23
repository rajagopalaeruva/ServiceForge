package com.serviceforge.testsupport;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Primary;

/**
 * Feature 4 test clock (ADR-026): adjustable, optionally ticking, counts reads. A subclass of
 * Clock because Clock.fixed cannot move. Test support only, no test methods.
 */
public final class Feature4Clock extends Clock {

    private final ZoneId zone = ZoneId.systemDefault();
    private Instant current = Instant.parse("2026-12-17T10:00:00Z");
    private long tickSeconds = 0;
    private int reads = 0;

    public synchronized void set(LocalDateTime time) {
        this.current = time.atZone(zone).toInstant();
    }

    public synchronized void setTick(long seconds) {
        this.tickSeconds = seconds;
    }

    public synchronized int reads() {
        return reads;
    }

    public synchronized void resetReads() {
        reads = 0;
    }

    @Override
    public ZoneId getZone() {
        return zone;
    }

    @Override
    public Clock withZone(ZoneId z) {
        return this;
    }

    @Override
    public synchronized Instant instant() {
        reads++;
        Instant result = current;
        current = current.plusSeconds(tickSeconds);
        return result;
    }

    /** Imported by the full-context tests: a differently named @Primary Clock (ClockOverrideContextTest). */
    @TestConfiguration
    public static class Config {
        @Bean
        @Primary
        Clock feature4TestClock() {
            return new Feature4Clock();
        }
    }
}
