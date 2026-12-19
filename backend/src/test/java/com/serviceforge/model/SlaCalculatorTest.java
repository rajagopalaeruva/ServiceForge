package com.serviceforge.model;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import org.junit.jupiter.api.Test;

/**
 * T-t1: calculator unit tests, written from spec 1.1 section 6 and 7 and ADR-025 Confirmation.
 * No Spring context, no real clock. All dates are 2026: 12-17 Thursday, 12-18 Friday,
 * 12-19 Saturday, 12-20 Sunday, 12-21 Monday.
 */
class SlaCalculatorTest {

    private static LocalDateTime t(int day, int hour, int minute) {
        return LocalDateTime.of(2026, 12, day, hour, minute, 0);
    }

    private static void due(Priority p, LocalDateTime created, LocalDateTime expected) {
        assertEquals(expected, SlaCalculator.dueAt(p, created), p + " created " + created);
    }

    private static SlaState scheduled(LocalDateTime now, LocalDateTime created, LocalDateTime due) {
        return SlaCalculator.state(JobStatus.SCHEDULED, now, created, due, null);
    }

    // ------------------------------------------------------------ due times

    @Test
    void F4_AC_6_P1_FourHoursAroundTheClock() {
        due(Priority.P1, t(17, 15, 30), t(17, 19, 30));
        due(Priority.P1, t(18, 22, 0), t(19, 2, 0));
    }

    @Test
    void F4_EC_5_P1_CrossesMidnightAndWeekendWithoutSkipping() {
        due(Priority.P1, t(18, 20, 0), t(19, 0, 0));
        due(Priority.P1, t(19, 22, 0), t(20, 2, 0));
        due(Priority.P1, t(20, 22, 30), t(21, 2, 30));
    }

    @Test
    void F4_AC_7_P2_ThursdayTenToFridayTen() {
        due(Priority.P2, t(17, 10, 0), t(18, 10, 0));
    }

    @Test
    void F4_AC_8_P2_FridayAfternoonSkipsTheWeekend() {
        due(Priority.P2, t(18, 15, 0), t(21, 15, 0));
    }

    @Test
    void F4_AC_9_P2_WeekendEarlyAndAfterHoursStarts() {
        due(Priority.P2, t(19, 12, 0), t(21, 17, 0));
        due(Priority.P2, t(17, 8, 0), t(17, 17, 0));
        due(Priority.P2, t(17, 17, 0), t(18, 17, 0));
        due(Priority.P2, t(17, 20, 0), t(18, 17, 0));
    }

    @Test
    void F4_EC_1_P2_CreatedExactlyAtOpeningOrClosing() {
        due(Priority.P2, t(17, 9, 0), t(17, 17, 0));
        due(Priority.P2, t(17, 17, 0), t(18, 17, 0));
        due(Priority.P2, t(18, 17, 0), t(21, 17, 0));
    }

    @Test
    void F4_EC_2_P2_FridayAfterFiveStartsMondayNine() {
        due(Priority.P2, t(18, 17, 30), t(21, 17, 0));
        due(Priority.P2, t(18, 18, 0), t(21, 17, 0));
        due(Priority.P2, t(18, 23, 59), t(21, 17, 0));
    }

    @Test
    void F4_AC_10_P3_ThreeBusinessDaysSameTime() {
        due(Priority.P3, t(17, 10, 0), t(22, 10, 0));
        due(Priority.P3, t(18, 14, 0), t(23, 14, 0));
    }

    @Test
    void F4_EC_3_P3_FridayDueOnWednesdaySameTime() {
        due(Priority.P3, t(18, 9, 0), t(23, 9, 0));
        due(Priority.P3, t(18, 16, 45), t(23, 16, 45));
    }

    @Test
    void F4_AC_11_P3_WeekendCountsFromMondayNine() {
        due(Priority.P3, t(19, 12, 0), t(24, 9, 0));
        due(Priority.P3, t(20, 12, 0), t(24, 9, 0));
    }

    @Test
    void F4_EC_4_P3_SaturdayAndSundayEdgesDueThursdayNine() {
        due(Priority.P3, t(19, 0, 0), t(24, 9, 0));
        due(Priority.P3, LocalDateTime.of(2026, 12, 20, 23, 59, 59), t(24, 9, 0));
    }

    // ------------------------------------------------------------ states

    @Test
    void F4_AC_12_P1_BoundariesAtHalfWindowAndDue() {
        LocalDateTime created = t(18, 10, 0);
        LocalDateTime due = t(18, 14, 0);
        assertEquals(SlaState.ON_TRACK, scheduled(t(18, 11, 59), created, due));
        assertEquals(SlaState.ON_TRACK, scheduled(t(18, 12, 0), created, due));
        assertEquals(SlaState.AT_RISK, scheduled(t(18, 12, 1), created, due));
        assertEquals(SlaState.AT_RISK, scheduled(t(18, 14, 0), created, due));
        assertEquals(SlaState.BREACHED, scheduled(t(18, 14, 1), created, due));
    }

    @Test
    void F4_AC_12_SubSecondNowReadsAsWholeSecond() {
        LocalDateTime created = t(18, 10, 0);
        LocalDateTime due = t(18, 14, 0);
        assertEquals(SlaState.ON_TRACK, scheduled(t(18, 12, 0).withNano(900_000_000), created, due));
        assertEquals(SlaState.AT_RISK, scheduled(t(18, 12, 1).withNano(900_000_000), created, due));
        assertEquals(SlaState.AT_RISK, scheduled(t(18, 14, 0).withNano(900_000_000), created, due));
        assertEquals(SlaState.BREACHED, scheduled(t(18, 14, 1).withNano(1), created, due));
    }

    @Test
    void F4_AC_12_IntegerBoundaryRemainingTimesTwoVersusWindow() {
        LocalDateTime created = LocalDateTime.of(2026, 12, 18, 10, 0, 0);
        // Even window of 10 seconds: remaining 5 (x 2 equals the window) is ON_TRACK, remaining 4 is AT_RISK.
        LocalDateTime due10 = created.plusSeconds(10);
        assertEquals(SlaState.ON_TRACK, scheduled(due10.minusSeconds(5), created, due10));
        assertEquals(SlaState.AT_RISK, scheduled(due10.minusSeconds(4), created, due10));
        // Odd window of 7 seconds: remaining 4 (x 2 is 8, above 7) is ON_TRACK, remaining 3 (6) is AT_RISK.
        LocalDateTime due7 = created.plusSeconds(7);
        assertEquals(SlaState.ON_TRACK, scheduled(due7.minusSeconds(4), created, due7));
        assertEquals(SlaState.AT_RISK, scheduled(due7.minusSeconds(3), created, due7));
        // A long window, one second either side of exactly half (4 hours, 7200 s left).
        LocalDateTime due4h = created.plusHours(4);
        assertEquals(SlaState.ON_TRACK, scheduled(due4h.minusSeconds(7200), created, due4h));
        assertEquals(SlaState.AT_RISK, scheduled(due4h.minusSeconds(7199), created, due4h));
    }

    @Test
    void F4_AC_33_P2_WindowCountedFromCreatedAtEvenWhenCountingStartsLater() {
        LocalDateTime created = t(18, 18, 0);
        LocalDateTime due = SlaCalculator.dueAt(Priority.P2, created);
        assertEquals(t(21, 17, 0), due);
        assertEquals(SlaState.ON_TRACK, scheduled(t(20, 5, 30), created, due));
        assertEquals(SlaState.AT_RISK, scheduled(t(20, 5, 31), created, due));
    }

    @Test
    void F4_AC_13_CompletedAtOrBeforeDueIsMetWhateverNowIs() {
        LocalDateTime created = t(18, 10, 0);
        LocalDateTime due = t(18, 14, 0);
        for (LocalDateTime now : new LocalDateTime[]{t(18, 13, 30), t(18, 14, 1), t(19, 9, 0), t(30, 9, 0)}) {
            assertEquals(SlaState.MET,
                    SlaCalculator.state(JobStatus.COMPLETED, now, created, due, t(18, 13, 0)), "closed 13:00, now " + now);
            assertEquals(SlaState.MET,
                    SlaCalculator.state(JobStatus.COMPLETED, now, created, due, t(18, 14, 0)), "closed 14:00, now " + now);
        }
    }

    @Test
    void F4_AC_14_CompletedAfterDueIsBreachedWhateverNowIs() {
        LocalDateTime created = t(18, 10, 0);
        LocalDateTime due = t(18, 14, 0);
        for (LocalDateTime now : new LocalDateTime[]{t(18, 14, 1), t(18, 15, 0), t(30, 9, 0)}) {
            assertEquals(SlaState.BREACHED,
                    SlaCalculator.state(JobStatus.COMPLETED, now, created, due, t(18, 14, 1)), "now " + now);
        }
    }

    @Test
    void F4_AC_15_CancelledIsNotApplicableBeforeAndAfterDue() {
        LocalDateTime created = t(18, 10, 0);
        LocalDateTime due = t(18, 14, 0);
        assertEquals(SlaState.NOT_APPLICABLE,
                SlaCalculator.state(JobStatus.CANCELLED, t(18, 11, 0), created, due, t(18, 11, 0)));
        assertEquals(SlaState.NOT_APPLICABLE,
                SlaCalculator.state(JobStatus.CANCELLED, t(19, 11, 0), created, due, t(18, 11, 0)));
    }

    @Test
    void F4_EC_9_ScheduledAfterDueIsBreachedAndCompletedFollowsClosedAt() {
        LocalDateTime created = t(18, 10, 0);
        LocalDateTime due = t(18, 14, 0);
        LocalDateTime later = t(25, 9, 0);
        assertEquals(SlaState.BREACHED, scheduled(later, created, due));
        assertEquals(SlaState.MET, SlaCalculator.state(JobStatus.COMPLETED, later, created, due, t(18, 12, 0)));
        assertEquals(SlaState.BREACHED, SlaCalculator.state(JobStatus.COMPLETED, later, created, due, t(18, 15, 0)));
    }

    @Test
    void F4_NFR_1_NowIsTakenFromTheGivenClockAndTruncatedToWholeSeconds() {
        Clock clock = Clock.fixed(Instant.parse("2026-12-17T10:00:00.987654321Z"), ZoneId.systemDefault());
        LocalDateTime expected = LocalDateTime.ofInstant(Instant.parse("2026-12-17T10:00:00Z"), ZoneId.systemDefault());
        assertEquals(expected, SlaCalculator.now(clock));
        assertEquals(SlaCalculator.now(clock), SlaCalculator.now(clock));
    }
}
