package com.serviceforge.controller;

import com.serviceforge.testsupport.Feature4Clock;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.annotation.Import;
import org.springframework.test.web.servlet.MvcResult;

import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** T-porder: the priority 400 comes after @Valid field errors and before the endTime check (ADR-027 DR-1, DR-6). */
@SpringBootTest(properties = "serviceforge.test.suite=f4-porder")
@AutoConfigureMockMvc
@Import(Feature4Clock.Config.class)
class Feature4PriorityOrderHttpTest extends Feature4HttpSupport {

    @BeforeEach
    void resetClock() {
        clock().set(T0);
    }
    private MvcResult badRange(String customer, String priorityJson, long tech) throws Exception {
        LocalDateTime start = freeDay().atTime(10, 0);
        return postRaw(bookingJson(tech, customer, start, start.minusHours(1), priorityJson));
    }

    @Test
    void F4_AC_29_Order_PriorityBeforeTheEndTimeCheck() throws Exception {
        int before = listing(TECH).size();
        MvcResult r = badRange("\"F4 order\"", "\"P4\"", TECH);
        assertEquals(400, code(r), r.getResponse().getContentAsString());
        assertEquals(PRIORITY_MESSAGE, message(r));
        assertEquals(before, listing(TECH).size());
    }

    @Test
    void F4_AC_29_Order_EqualStartAndEndWithBadPriorityStillPriority() throws Exception {
        LocalDateTime start = freeDay().atTime(10, 0);
        MvcResult r = postRaw(bookingJson(TECH, "\"F4 order\"", start, start, "null"));
        assertEquals(400, code(r));
        assertEquals(PRIORITY_MESSAGE, message(r));
    }

    @Test
    void F4_AC_29_Order_SameTimesWithValidPriorityGiveTheExistingEndTimeMessage() throws Exception {
        MvcResult r = badRange("\"F4 order\"", "\"P1\"", TECH);
        assertEquals(400, code(r), r.getResponse().getContentAsString());
        assertTrue(message(r).contains("endTime"), message(r));
        assertTrue(!message(r).contains("priority"), message(r));
        MvcResult noPriority = badRange("\"F4 order\"", null, TECH);
        assertEquals(message(noPriority), message(r), "same message with and without a valid priority");
    }

    @Test
    void F4_AC_31_Order_BlankCustomerNameBeatsBothEndTimeAndPriority() throws Exception {
        MvcResult bad = badRange("\" \"", "\"P4\"", TECH);
        MvcResult reference = badRange("\" \"", "\"P1\"", TECH);
        assertEquals(400, code(bad));
        assertTrue(message(bad).contains("customerName"), message(bad));
        assertTrue(!message(bad).contains("priority"), message(bad));
        assertEquals(message(reference), message(bad));
    }
}
