package com.serviceforge.model;

import java.time.Clock;
import java.time.DayOfWeek;
import java.time.Duration;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.time.temporal.ChronoUnit;

/**
 * Pure SLA rules (ADR-025, ADR-026): due times (FR-5 to FR-7) and the state (FR-8). No Spring, no
 * I/O, no lock, and no clock of its own except {@link #SYSTEM_CLOCK} and {@link #now(Clock)}.
 * All comparisons use whole seconds and integer arithmetic.
 */
public final class SlaCalculator {

    /** The one system clock: server local time (A-1). */
    public static final Clock SYSTEM_CLOCK = Clock.systemDefaultZone();

    /** A SCHEDULED job is AT_RISK when less than this percent of its SLA window is left (A-3). */
    public static final int AT_RISK_REMAINING_PERCENT = 50;

    private static final LocalTime OPENING = LocalTime.of(9, 0);
    private static final LocalTime CLOSING = LocalTime.of(17, 0);
    private static final long P1_HOURS = 4;
    private static final long P2_BUSINESS_HOURS = 8;
    private static final int P3_BUSINESS_DAYS = 3;

    private SlaCalculator() {
    }

    /** The one read of the time: the clock's local time in whole seconds. */
    public static LocalDateTime now(Clock clock) {
        return LocalDateTime.now(clock).truncatedTo(ChronoUnit.SECONDS);
    }

    /** FR-5 to FR-7: the due time for a priority and a booking time. */
    public static LocalDateTime dueAt(Priority priority, LocalDateTime createdAt) {
        LocalDateTime created = createdAt.truncatedTo(ChronoUnit.SECONDS);
        switch (priority) {
            case P1:
                return created.plusHours(P1_HOURS);
            case P2:
                return addBusinessHours(created);
            case P3:
            default:
                return addBusinessDays(created);
        }
    }

    /** FR-8, FR-9, A-3, A-4: the state at {@code now}. A closed job with null closedAt is treated as closed at now. */
    public static SlaState state(JobStatus status, LocalDateTime now, LocalDateTime createdAt,
                                 LocalDateTime slaDueAt, LocalDateTime closedAt) {
        if (status == JobStatus.CANCELLED) {
            return SlaState.NOT_APPLICABLE;
        }
        LocalDateTime due = slaDueAt.truncatedTo(ChronoUnit.SECONDS);
        if (status == JobStatus.COMPLETED) {
            LocalDateTime closed = closedAt == null ? now : closedAt;
            return closed.truncatedTo(ChronoUnit.SECONDS).isAfter(due) ? SlaState.BREACHED : SlaState.MET;
        }
        LocalDateTime current = now.truncatedTo(ChronoUnit.SECONDS);
        if (current.isAfter(due)) {
            return SlaState.BREACHED;
        }
        if (current.isEqual(due)) {
            return SlaState.AT_RISK;
        }
        long remaining = Duration.between(current, due).getSeconds();
        long window = Duration.between(createdAt.truncatedTo(ChronoUnit.SECONDS), due).getSeconds();
        return remaining * 100 >= window * AT_RISK_REMAINING_PERCENT ? SlaState.ON_TRACK : SlaState.AT_RISK;
    }

    private static boolean isBusinessDay(LocalDate date) {
        DayOfWeek day = date.getDayOfWeek();
        return day != DayOfWeek.SATURDAY && day != DayOfWeek.SUNDAY;
    }

    private static LocalDate nextBusinessDay(LocalDate date) {
        LocalDate next = date.plusDays(1);
        while (!isBusinessDay(next)) {
            next = next.plusDays(1);
        }
        return next;
    }

    /** The moment counting starts: now if inside business hours, else the next opening. */
    private static LocalDateTime nextOpening(LocalDateTime moment) {
        LocalDate date = moment.toLocalDate();
        if (isBusinessDay(date)) {
            if (moment.toLocalTime().isBefore(OPENING)) {
                return date.atTime(OPENING);
            }
            if (moment.toLocalTime().isBefore(CLOSING)) {
                return moment;
            }
        }
        return nextBusinessDay(date).atTime(OPENING);
    }

    private static LocalDateTime addBusinessHours(LocalDateTime created) {
        LocalDateTime cursor = nextOpening(created);
        long remaining = Duration.ofHours(P2_BUSINESS_HOURS).getSeconds();
        while (true) {
            long availableToday = Duration.between(cursor, cursor.toLocalDate().atTime(CLOSING)).getSeconds();
            if (remaining <= availableToday) {
                return cursor.plusSeconds(remaining);
            }
            remaining -= availableToday;
            cursor = nextBusinessDay(cursor.toLocalDate()).atTime(OPENING);
        }
    }

    private static LocalDateTime addBusinessDays(LocalDateTime created) {
        LocalDateTime cursor = created;
        if (!isBusinessDay(cursor.toLocalDate())) {
            cursor = nextBusinessDay(cursor.toLocalDate()).atTime(OPENING);
        }
        LocalTime timeOfDay = cursor.toLocalTime();
        LocalDate date = cursor.toLocalDate();
        for (int i = 0; i < P3_BUSINESS_DAYS; i++) {
            date = nextBusinessDay(date);
        }
        return date.atTime(timeOfDay);
    }
}
