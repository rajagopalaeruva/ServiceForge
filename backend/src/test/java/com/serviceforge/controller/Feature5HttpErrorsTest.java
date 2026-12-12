package com.serviceforge.controller;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Feature 5, T-8 part 2a: status, technicianId, page and size errors (AC-11, 13, 14, 20 to 22, 31). */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class Feature5HttpErrorsTest extends Feature5HttpErrorsSupport {

    @Test
    void F5_AC_11_invalidValuesReturn400NamingTheParameter() throws Exception {
        rejectsEach("status=BOGUS", "status=completed", "technicianId=abc", "page=-1", "page=x", "size=0",
                "size=101", "size=x", "status=", "page=", "size=");
    }

    @Test
    void F5_AC_13_unknownTechnicianReturns404WithMessage() throws Exception {
        notFound("999");
        notFound("0");
        notFound("-1");
    }

    @Test
    void F5_AC_14_firstFailingCheckIsReportedAnd400BeatsTheUnknownTechnician() throws Exception {
        rejects("status=BOGUS&technicianId=abc&page=-1&size=0", "status", "technicianId", "page", "size");
        rejects("technicianId=999&size=0", "size");
    }

    @Test
    void F5_AC_20_repeatedParameterReturns400AndStoreIsUnchanged() throws Exception {
        rejectsEach("status=SCHEDULED&status=COMPLETED", "technicianId=1&technicianId=2", "page=0&page=1",
                "size=5&size=6");
    }

    @Test
    void F5_AC_21_numericLimits() throws Exception {
        Map<Long, String> before = snapshot();
        rejects("technicianId=9223372036854775808", "technicianId");
        rejects("page=2147483648", "page");
        rejects("size=2147483648", "size");
        notFound("9223372036854775807");
        Reply r = get("page=2147483647&size=100");
        assertEquals(200, r.status(), r.body());
        assertEquals(0, r.json().path("items").size());
        assertEquals(storeJobs().size(), r.json().path("totalItems").asLong());
        assertEquals(2147483647, r.json().path("page").asInt());
        assertEquals(before, snapshot());
    }

    @Test
    void F5_AC_22_malformedNumbersAndPaddedTextAreRejected() throws Exception {
        rejectsEach("technicianId=1.5", "technicianId=+1", "technicianId=%201", "technicianId=1%20", "page=+1",
                "page=1.0", "size=1e1", "status=%20COMPLETED", "technicianId=-", "technicianId=-0",
                "technicianId=007", "page=-", "page=-0", "page=007", "size=-", "size=-0", "size=007");
    }

    @Test
    void F5_AC_31_sizeAboveHundredIsRejectedNotClamped() throws Exception {
        rejects("size=101", "size");
        rejects("size=1000", "size");
        Reply max = get("size=100");
        assertEquals(200, max.status());
        assertEquals(100, max.json().path("size").asInt());
        Reply def = get(null);
        assertEquals(200, def.status());
        assertEquals(20, def.json().path("size").asInt());
    }

    @Test
    void F5_EC_2_size101Returns400NamingSize() throws Exception {
        rejects("size=101", "size");
    }

    @Test
    void F5_EC_3_sizeZeroAndNegativePageReturn400() throws Exception {
        rejects("size=0", "size");
        rejects("page=-1", "page");
    }

    @Test
    void F5_EC_5_emptyValuesReturn400NamingTheParameter() throws Exception {
        rejects("status=", "status");
        rejects("page=", "page");
        rejects("size=", "size");
    }

    @Test
    void F5_EC_6_lowerCaseStatusReturn400NamingStatus() throws Exception {
        rejects("status=completed", "status");
    }

    @Test
    void F5_EC_7_wellFormedUnknownTechnicianIdsReturn404() throws Exception {
        notFound("0");
        notFound("-1");
        notFound("999");
    }

    @Test
    void F5_EC_8_repeatedParameterReturn400NamingTheParameter() throws Exception {
        rejects("status=SCHEDULED&status=COMPLETED", "status");
        rejects("size=5&size=6", "size");
    }

    @Test
    void F5_EC_10_twoBadParametersReportTheFirstInOrder() throws Exception {
        rejects("page=-1&size=0", "page", "size");
        rejects("size=0&technicianId=abc", "technicianId", "size");
        rejects("size=0&page=x&status=BOGUS", "status", "page", "size");
    }

    @Test
    void F5_EC_11_badParameterBeats404() throws Exception {
        rejects("status=BOGUS&technicianId=999", "status");
        rejects("technicianId=999&page=-1", "page");
    }

    @Test
    void F5_EC_15_technicianIdAboveSixtyFourBitMaximumReturn400() throws Exception {
        rejects("technicianId=9223372036854775808", "technicianId");
    }

    @Test
    void F5_EC_16_technicianIdAtSixtyFourBitMaximumReturn404() throws Exception {
        notFound("9223372036854775807");
    }

    @Test
    void F5_EC_17_technicianIdMalformedOrPaddedReturn400() throws Exception {
        rejectsEach("technicianId=1.5", "technicianId=+1", "technicianId=%201", "technicianId=1%20");
    }

    @Test
    void F5_EC_18_pageOrSizeAboveThirtyTwoBitMaximumReturn400() throws Exception {
        rejects("page=2147483648", "page");
        rejects("size=2147483648", "size");
    }

    @Test
    void F5_EC_19_pageAtThirtyTwoBitMaximumReturnsEmptyItems() throws Exception {
        Reply r = get("page=2147483647&size=100");
        assertEquals(200, r.status(), r.body());
        assertEquals(0, r.json().path("items").size());
        long total = r.json().path("totalItems").asLong();
        assertEquals(storeJobs().size(), total);
        assertEquals((total + 99) / 100, r.json().path("totalPages").asLong());
        assertTrue(total > 0);
    }

    @Test
    void F5_EC_20_signedDecimalAndExponentPageOrSizeReturn400() throws Exception {
        rejectsEach("page=+1", "page=1.0", "size=+1", "size=1.0", "size=1e1");
    }

    @Test
    void F5_EC_21_paddedStatusReturns400NamingStatus() throws Exception {
        rejects("status=%20COMPLETED", "status");
        rejects("status=COMPLETED%20", "status");
    }

    @Test
    void F5_EC_23_dashZeroDashAndLeadingZerosReturn400() throws Exception {
        rejectsEach("technicianId=-", "technicianId=-0", "technicianId=007", "page=-", "page=-0", "page=007",
                "size=-", "size=-0", "size=007");
    }

    @Test
    void F5_EC_30_sizeAboveHundredIsNotClamped() throws Exception {
        Reply a = get("size=101");
        assertEquals(400, a.status(), a.body());
        Reply b = get("size=1000");
        assertEquals(400, b.status(), b.body());
        rejects("size=101", "size");
        rejects("size=1000", "size");
    }
}