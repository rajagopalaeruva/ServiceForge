package com.serviceforge.controller;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.serviceforge.dto.JobSortField;
import com.serviceforge.dto.SortDirection;
import com.serviceforge.exception.InvalidRequestException;
import com.serviceforge.model.JobStatus;
import org.junit.jupiter.api.Test;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;

/** T-3 Developer unit tests for JobListParameters (ADR-018, recheck 4.1). */
class JobListParametersUnitTest {

    private static MultiValueMap<String, String> map(String... kv) {
        MultiValueMap<String, String> m = new LinkedMultiValueMap<>();
        for (int i = 0; i < kv.length; i += 2) {
            m.add(kv[i], kv[i + 1]);
        }
        return m;
    }

    private static String reject(String name, String value) {
        InvalidRequestException e = assertThrows(InvalidRequestException.class,
                () -> JobListParameters.from(map(name, value)));
        assertTrue(e.getMessage().contains(name), "names " + name);
        if (!value.isEmpty()) {
            assertFalse(e.getMessage().contains(value), "does not echo the value");
        }
        return e.getMessage();
    }

    @Test
    void F5U_defaultsWhenNothingGiven() {
        JobListParameters p = JobListParameters.from(map());
        assertNull(p.getStatus());
        assertNull(p.getTechnicianId());
        assertEquals(0, p.getPage());
        assertEquals(20, p.getSize());
        assertNull(p.getSortBy());
        assertNull(p.getSortDir());
    }

    @Test
    void F5U_validValuesAreMapped() {
        JobListParameters p = JobListParameters.from(map("status", "COMPLETED", "technicianId", "-5",
                "page", "0", "size", "100", "sortBy", "customerName", "sortDir", "desc"));
        assertEquals(JobStatus.COMPLETED, p.getStatus());
        assertEquals(-5L, p.getTechnicianId());
        assertEquals(0, p.getPage());
        assertEquals(100, p.getSize());
        assertEquals(JobSortField.CUSTOMER_NAME, p.getSortBy());
        assertEquals(SortDirection.DESC, p.getSortDir());
    }

    @Test
    void F5U_allSixSortByNamesMap() {
        String[] names = {"id", "technicianId", "customerName", "startTime", "endTime", "status"};
        JobSortField[] fields = JobSortField.values();
        for (int i = 0; i < names.length; i++) {
            assertEquals(fields[i], JobListParameters.from(map("sortBy", names[i])).getSortBy());
        }
        assertEquals(SortDirection.ASC, JobListParameters.from(map("sortDir", "asc")).getSortDir());
    }

    @Test
    void F5U_numberPatternsRejected() {
        for (String bad : new String[] {"-", "-0", "007", "+1", " 1", "1 ", "1.5", "1e1", "0x10", "010", "abc"}) {
            reject("page", bad);
            reject("technicianId", bad);
        }
    }

    @Test
    void F5U_rangesAreChecked() {
        reject("page", "-1");
        reject("page", "2147483648");
        reject("size", "0");
        reject("size", "101");
        reject("size", "1000");
        reject("technicianId", "9223372036854775808");
        assertEquals(2147483647, JobListParameters.from(map("page", "2147483647")).getPage());
        assertEquals(9223372036854775807L,
                JobListParameters.from(map("technicianId", "9223372036854775807")).getTechnicianId());
    }

    @Test
    void F5U_emptyAndBareNameRejected() {
        for (String name : new String[] {"status", "technicianId", "page", "size", "sortBy", "sortDir"}) {
            reject(name, "");
            MultiValueMap<String, String> bare = new LinkedMultiValueMap<>();
            bare.add(name, null);
            assertThrows(InvalidRequestException.class, () -> JobListParameters.from(bare));
        }
    }

    @Test
    void F5U_repeatedRejectedNamingTheParameter() {
        for (String name : new String[] {"status", "technicianId", "page", "size", "sortBy", "sortDir"}) {
            MultiValueMap<String, String> m = map(name, "x", name, "y");
            InvalidRequestException e = assertThrows(InvalidRequestException.class,
                    () -> JobListParameters.from(m));
            assertTrue(e.getMessage().contains(name));
        }
    }

    @Test
    void F5U_statusMustMatchExactly() {
        reject("status", "scheduled");
        reject("status", "SCHEDULED ");
        reject("status", "DONE");
    }

    @Test
    void F5U_sortNamesAreCaseSensitiveAndNotPadded() {
        reject("sortBy", "ID");
        reject("sortBy", "customername");
        reject("sortBy", " id");
        reject("sortBy", "name");
        reject("sortDir", "ASC");
        reject("sortDir", " asc");
        reject("sortDir", "up");
    }

    @Test
    void F5U_validationOrderIsStatusTechnicianPageSizeSortBySortDir() {
        String[] names = {"status", "technicianId", "page", "size", "sortBy", "sortDir"};
        for (int i = 0; i < names.length; i++) {
            for (int j = i + 1; j < names.length; j++) {
                MultiValueMap<String, String> m = map(names[j], "bad!", names[i], "bad!");
                InvalidRequestException e = assertThrows(InvalidRequestException.class,
                        () -> JobListParameters.from(m));
                assertTrue(e.getMessage().contains(names[i]), names[i] + " before " + names[j]);
            }
        }
    }

    @Test
    void F5U_unknownAndWrongCaseNamesAreIgnored() {
        JobListParameters p = JobListParameters.from(map("foo", "bar", "Page", "x", "SIZE", "", "sortby", "zz"));
        assertEquals(0, p.getPage());
        assertEquals(20, p.getSize());
        assertNull(p.getSortBy());
    }
}