package com.serviceforge.controller;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Feature 5, T-8 part 2b: sort-parameter errors, unknown parameters, message hygiene (AC-29 to 33, NFR-1). */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class Feature5HttpErrorsSortTest extends Feature5HttpErrorsSupport {

    @Test
    void F5_AC_29_invalidSortValuesReturn400AndStoreIsUnchanged() throws Exception {
        rejectsEach("sortBy=bogus", "sortBy=ID", "sortBy=Status", "sortBy=", "sortBy=%20id", "sortBy=id%20",
                "sortDir=ASC", "sortDir=Desc", "sortDir=up", "sortDir=", "sortDir=%20asc");
    }

    @Test
    void F5_AC_30_repeatedSortParameterReturns400AndStoreIsUnchanged() throws Exception {
        rejectsEach("sortBy=id&sortBy=status", "sortDir=asc&sortDir=desc");
    }

    @Test
    void F5_AC_32_firstFailingCheckAmongSortParameters() throws Exception {
        rejects("size=0&sortBy=bogus&sortDir=up", "size", "sortBy", "sortDir");
        rejects("sortBy=bogus&sortDir=up", "sortBy", "sortDir");
        rejects("sortDir=up&technicianId=999", "sortDir", "No technician");
        rejects("size=5&size=6&sortBy=bogus", "size", "sortBy");
        rejects("sortBy=id&sortBy=status&sortDir=up", "sortBy", "sortDir");
        rejects("sortBy=id&sortDir=up&sortDir=asc&technicianId=999", "sortDir", "No technician");
    }

    @Test
    void F5_AC_33_unknownParametersAreIgnoredAndStoreIsUnchanged() throws Exception {
        Map<Long, String> before = snapshot();
        Reply plain = get(null);
        assertEquals(200, plain.status());
        assertEquals(plain.body(), get("sort=startTime").body());
        assertEquals(plain.body(), get("sortby=status").body());
        assertEquals(plain.body(), get("order=desc").body());
        assertEquals(plain.body(), get("foo=bar").body());
        assertEquals(plain.body(), get("foo=").body());
        Reply desc = get("sortDir=desc");
        assertEquals(200, desc.status());
        assertEquals(desc.body(), get("sort=startTime&sortDir=desc").body());
        rejects("foo=bar&size=0", "size");
        assertEquals(before, snapshot());
    }

    @Test
    void F5_EC_24_sortByOutsideTheListOrWrongCaseReturn400() throws Exception {
        rejects("sortBy=bogus", "sortBy");
        rejects("sortBy=ID", "sortBy");
        rejects("sortBy=Status", "sortBy");
    }

    @Test
    void F5_EC_25_sortDirOtherThanAscOrDescReturn400() throws Exception {
        rejects("sortDir=ASC", "sortDir");
        rejects("sortDir=Desc", "sortDir");
        rejects("sortDir=up", "sortDir");
    }

    @Test
    void F5_EC_26_emptyOrPaddedSortValuesReturn400() throws Exception {
        rejects("sortBy=", "sortBy");
        rejects("sortDir=", "sortDir");
        rejects("sortBy=%20id", "sortBy");
        rejects("sortBy=id%20", "sortBy");
        rejects("sortDir=%20asc", "sortDir");
        rejects("sortDir=asc%20", "sortDir");
    }

    @Test
    void F5_EC_27_repeatedSortParametersReturn400() throws Exception {
        rejects("sortBy=id&sortBy=status", "sortBy");
        rejects("sortDir=asc&sortDir=desc", "sortDir");
    }

    @Test
    void F5_EC_31_badSortParameterOrdersAgainstOtherChecks() throws Exception {
        rejects("sortBy=bogus&technicianId=999", "sortBy", "No technician");
        rejects("size=0&sortBy=bogus", "size", "sortBy");
        rejects("page=-1&sortDir=up", "page", "sortDir");
    }

    @Test
    void F5_EC_34_unknownParametersIncludingMisspeltSortAreIgnored() throws Exception {
        Reply plain = get(null);
        assertEquals(200, plain.status());
        assertEquals(plain.body(), get("sort=startTime").body());
        assertEquals(plain.body(), get("sortby=status").body());
        assertEquals(plain.body(), get("order=desc").body());
    }

    @Test
    void F5_NFR_1_everyRejectionKindHasAnApiErrorMessageWithoutInternalsOrTheRejectedValue() throws Exception {
        String[][] cases = {
                {"status=ZZBogusZZ", "ZZBogusZZ"},
                {"status=", null},
                {"technicianId=abcQQ", "abcQQ"},
                {"technicianId=9223372036854775808", "9223372036854775808"},
                {"technicianId=1.5", "1.5"},
                {"page=-4242", "-4242"},
                {"page=xyzzy", "xyzzy"},
                {"page=2147483648", "2147483648"},
                {"size=9876", "9876"},
                {"size=qwertz", "qwertz"},
                {"size=0", null},
                {"sortBy=qqbogus", "qqbogus"},
                {"sortDir=qqup", "qqup"},
                {"sortBy=id&sortBy=status", null},
                {"status=A1&status=B2", "A1"},
                {"technicianId=999", null}
        };
        for (String[] c : cases) {
            Reply r = get(c[0]);
            assertTrue(r.status() == 400 || r.status() == 404, c[0] + " -> " + r.status());
            String m = message(r);
            assertFalse(m.isBlank(), c[0] + " has an empty message: " + r.body());
            assertNoInternals(c[0], m);
            if (c[1] != null && r.status() == 400) {
                assertFalse(m.contains(c[1]), c[0] + " message holds the rejected value: " + m);
            }
        }
    }

    @Test
    void ADR018_unknownQueryParametersAreIgnored() throws Exception {
        Reply plain = get(null);
        assertEquals(200, plain.status());
        assertEquals(plain.body(), get("foo=1").body());
        assertEquals(plain.body(), get("sort=id").body());
        assertEquals(plain.body(), get("Status=x").body());
        assertEquals(plain.body(), get("foo=1&foo=2").body());
    }
}