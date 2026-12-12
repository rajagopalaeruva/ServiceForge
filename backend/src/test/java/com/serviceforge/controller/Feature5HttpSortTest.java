package com.serviceforge.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.serviceforge.model.Job;
import com.serviceforge.model.JobStatus;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Function;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Feature 5, T-18: sorting over HTTP (AC-24, AC-25, AC-27, AC-28, AC-35, EC-28, EC-29, EC-33).
 * Written from the spec and ADR-019 only. Jobs are created through the store with no null field.
 * Each method uses its own far-future day so shared-store bookings never overlap other tests.
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class Feature5HttpSortTest extends Feature5HttpSupport {

    private static final String[] SORT_FIELDS = {"id", "technicianId", "customerName", "startTime", "endTime", "status"};

    private long add(long tech, String customer, LocalDateTime start, LocalDateTime end, JobStatus status) {
        Job job = new Job(dataStore.nextJobId(), tech, customer, start, end, status);
        dataStore.save(job);
        return job.getId();
    }

    /** AC-24 data: Zed/adam, start order differs from end order, all statuses, technicians 2 and 10, highest id >= 10. */
    private List<Long> createSortData(LocalDateTime day) {
        List<Long> created = new ArrayList<>();
        created.add(add(2, "Zed", day.withHour(10), day.withHour(18), JobStatus.SCHEDULED));
        created.add(add(10, "adam", day.withHour(11), day.withHour(12), JobStatus.COMPLETED));
        created.add(add(10, "Zed", day.withHour(9), day.withHour(20), JobStatus.CANCELLED));
        created.add(add(2, "adam", day.withHour(13), day.withHour(14), JobStatus.COMPLETED));
        created.add(add(2, "Zed", day.withHour(15), day.withHour(16), JobStatus.SCHEDULED));
        created.add(add(10, "adam", day.withHour(8), day.withHour(19), JobStatus.SCHEDULED));
        while (dataStore.getAllJobs().stream().mapToLong(Job::getId).max().orElse(0) < 10) {
            created.add(add(2, "Zed", day.withHour(17), day.withHour(17).plusMinutes(30), JobStatus.SCHEDULED));
        }
        return created;
    }

    private Map<Long, Job> byId() {
        return storeJobs().stream().collect(Collectors.toMap(Job::getId, j -> j));
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    private int compareField(String field, Job a, Job b) {
        Function<Job, Comparable> f = switch (field) {
            case "id" -> Job::getId;
            case "technicianId" -> Job::getTechnicianId;
            case "customerName" -> Job::getCustomerName;
            case "startTime" -> Job::getStartTime;
            case "endTime" -> Job::getEndTime;
            case "status" -> j -> j.getStatus().ordinal();
            default -> throw new IllegalArgumentException(field);
        };
        return f.apply(a).compareTo(f.apply(b));
    }

    /** Walks pages of the given size and returns the items; also fills totalItems[0] from the first response. */
    private List<JsonNode> walkSize(String query, int size, long[] totalItems) throws Exception {
        List<JsonNode> all = new ArrayList<>();
        int page = 0;
        while (true) {
            Reply r = get("size=" + size + "&page=" + page + (query == null || query.isEmpty() ? "" : "&" + query));
            assertEquals(200, r.status(), r.body());
            JsonNode j = r.json();
            if (page == 0 && totalItems != null) {
                totalItems[0] = j.path("totalItems").asLong();
            }
            j.path("items").forEach(all::add);
            page++;
            if (page >= j.path("totalPages").asInt()) {
                return all;
            }
        }
    }

    private void assertOrdered(String field, boolean desc, List<Long> orderedIds, Map<Long, Job> jobs) {
        for (int i = 1; i < orderedIds.size(); i++) {
            Job prev = jobs.get(orderedIds.get(i - 1));
            Job cur = jobs.get(orderedIds.get(i));
            int c = compareField(field, prev, cur);
            if (desc) {
                c = -c;
            }
            String where = field + (desc ? " desc" : " asc") + " at position " + i + " ids " + prev.getId() + "," + cur.getId();
            assertTrue(c <= 0, "order violated: " + where);
            if (c == 0) {
                assertTrue(prev.getId() < cur.getId(), "tie not by id ascending: " + where);
            }
        }
    }

    private void checkSortWalks(boolean desc, LocalDateTime day) throws Exception {
        List<Long> created = createSortData(day);
        Map<Long, Job> jobs = byId();
        for (String field : SORT_FIELDS) {
            String dir = desc ? "&sortDir=desc" : "&sortDir=asc";
            long[] total = new long[1];
            List<Long> withDir = ids(toArray(walkSize("sortBy=" + field + dir, 100, total)));
            assertEquals(total[0], withDir.size(), field + ": item count equals totalItems");
            assertEquals(new HashSet<>(withDir).size(), withDir.size(), field + ": no duplicate ids");
            assertTrue(withDir.containsAll(created), field + ": created jobs are listed");
            assertOrdered(field, desc, withDir, jobs);
            if (!desc) {
                List<Long> noDir = ids(toArray(walkSize("sortBy=" + field, 100, null)));
                assertEquals(withDir, noDir, field + ": default sortDir equals asc");
            }
            if (field.equals("customerName")) {
                Long zed = created.get(0);
                Long adam = created.get(1);
                int zedAt = withDir.indexOf(zed);
                int adamAt = withDir.indexOf(adam);
                if (desc) {
                    assertTrue(adamAt < zedAt, "desc: adam before Zed");
                } else {
                    assertTrue(zedAt < adamAt, "asc: Zed before adam");
                }
            }
            if (field.equals("technicianId")) {
                Long tech2 = created.get(0);
                Long tech10 = created.get(1);
                if (desc) {
                    assertTrue(withDir.indexOf(tech10) < withDir.indexOf(tech2), "desc: technician 10 before 2");
                } else {
                    assertTrue(withDir.indexOf(tech2) < withDir.indexOf(tech10), "asc: technician 2 before 10");
                }
            }
        }
    }

    private JsonNode toArray(List<JsonNode> nodes) {
        var arr = mapper.createArrayNode();
        nodes.forEach(arr::add);
        return arr;
    }

    @Test
    void F5_AC_24_sortAscendingOrdersEveryFieldPerSpec() throws Exception {
        checkSortWalks(false, LocalDateTime.of(2037, 3, 2, 0, 0));
    }

    @Test
    void F5_AC_25_sortDescendingOrdersEveryFieldPerSpec() throws Exception {
        checkSortWalks(true, LocalDateTime.of(2037, 3, 3, 0, 0));
    }

    @Test
    void F5_AC_27_equalStatusTiesAreByIdAndPagingShowsEachJobOnce() throws Exception {
        LocalDateTime day = LocalDateTime.of(2037, 3, 4, 0, 0);
        add(2, "Zed", day.withHour(8), day.withHour(9), JobStatus.COMPLETED);
        add(2, "adam", day.withHour(10), day.withHour(11), JobStatus.COMPLETED);
        add(2, "Zed", day.withHour(12), day.withHour(13), JobStatus.COMPLETED);
        add(2, "adam", day.withHour(14), day.withHour(15), JobStatus.CANCELLED);
        Map<Long, Job> jobs = byId();
        Set<Long> expected = new HashSet<>(jobs.keySet());
        for (String dir : new String[]{"asc", "desc"}) {
            List<Long> walk = ids(toArray(walkSize("sortBy=status&sortDir=" + dir, 100, null)));
            assertOrdered("status", dir.equals("desc"), walk, jobs);
        }
        List<Long> small = ids(toArray(walkSize("sortBy=status&sortDir=desc", 2, null)));
        List<Long> large = ids(toArray(walkSize("sortBy=status&sortDir=desc", 100, null)));
        assertEquals(small, large, "size=2 and size=100 walks give the same sequence");
        for (List<Long> walk : List.of(small, large)) {
            assertEquals(walk.size(), new HashSet<>(walk).size(), "no duplicate id");
            assertEquals(expected, new HashSet<>(walk), "exactly the ids in the store");
        }
        assertOrdered("status", true, small, jobs);
    }

    @Test
    void F5_AC_28_sortDirWithoutSortByOrdersById() throws Exception {
        createSortData(LocalDateTime.of(2037, 3, 5, 0, 0));
        List<Long> desc = ids(toArray(walkSize("sortDir=desc", 3, null)));
        List<Long> asc = ids(toArray(walkSize("sortDir=asc", 3, null)));
        for (int i = 1; i < desc.size(); i++) {
            assertTrue(desc.get(i - 1) > desc.get(i), "strictly descending at " + i);
        }
        for (int i = 1; i < asc.size(); i++) {
            assertTrue(asc.get(i - 1) < asc.get(i), "strictly ascending at " + i);
        }
        assertEquals(desc.size(), asc.size());
    }

    /** Shared by AC-35 and EC-33: filter, then sort, then page. */
    private void checkFilterSortPage(LocalDateTime day) throws Exception {
        // different startTime values, created so that start order differs from id order
        add(2, "Zed", day.withHour(12), day.withHour(13), JobStatus.COMPLETED);
        add(2, "adam", day.withHour(8), day.withHour(9), JobStatus.COMPLETED);
        add(2, "Zed", day.withHour(16), day.withHour(17), JobStatus.COMPLETED);
        add(2, "adam", day.withHour(10), day.withHour(11), JobStatus.COMPLETED);
        add(2, "Zed", day.withHour(14), day.withHour(15), JobStatus.SCHEDULED);
        List<Job> completed = storeJobs().stream().filter(j -> j.getStatus() == JobStatus.COMPLETED).collect(Collectors.toList());
        List<Job> sorted = new ArrayList<>(completed);
        sorted.sort(Comparator.comparing(Job::getStartTime).reversed().thenComparing(Job::getId));
        List<Long> expectedItems = sorted.stream().skip(2).limit(2).map(Job::getId).collect(Collectors.toList());
        long total = completed.size();
        Reply r = get("status=COMPLETED&sortBy=startTime&sortDir=desc&size=2&page=1");
        assertEquals(200, r.status(), r.body());
        JsonNode j = r.json();
        assertEquals(expectedItems, ids(j.path("items")));
        assertEquals(total, j.path("totalItems").asLong());
        assertEquals(1, j.path("page").asInt());
        assertEquals(2, j.path("size").asInt());
        assertEquals((total + 1) / 2, j.path("totalPages").asLong());
    }

    @Test
    void F5_AC_35_filterThenSortThenPageGivesThirdAndFourthCompletedJob() throws Exception {
        checkFilterSortPage(LocalDateTime.of(2037, 3, 6, 0, 0));
    }

    @Test
    void F5_EC_33_filterSortAndPagingTogetherCountOnlyFilteredJobs() throws Exception {
        LocalDateTime day = LocalDateTime.of(2037, 3, 7, 0, 0);
        checkFilterSortPage(day);
        long all = storeJobs().size();
        long completed = storeJobs().stream().filter(j -> j.getStatus() == JobStatus.COMPLETED).count();
        assertTrue(completed < all, "store holds jobs that are not COMPLETED");
        Reply r = get("status=COMPLETED&sortBy=startTime&sortDir=desc&size=2&page=1");
        assertEquals(completed, r.json().path("totalItems").asLong());
    }

    @Test
    void F5_EC_28_sortDirWithoutSortByIsIdInThatDirection() throws Exception {
        LocalDateTime day = LocalDateTime.of(2037, 3, 8, 0, 0);
        add(2, "Zed", day.withHour(10), day.withHour(11), JobStatus.SCHEDULED);
        add(10, "adam", day.withHour(8), day.withHour(9), JobStatus.COMPLETED);
        List<Long> storeAsc = storeJobs().stream().map(Job::getId).sorted().collect(Collectors.toList());
        List<Long> desc = ids(toArray(walkSize("sortDir=desc", 100, null)));
        List<Long> asc = ids(toArray(walkSize("sortDir=asc", 100, null)));
        List<Long> reversed = new ArrayList<>(storeAsc);
        java.util.Collections.reverse(reversed);
        assertEquals(reversed, desc);
        assertEquals(storeAsc, asc);
    }

    @Test
    void F5_EC_29_equalValuesTieByIdAscendingInBothDirectionsAndPagingShowsEachJobOnce() throws Exception {
        LocalDateTime day = LocalDateTime.of(2037, 3, 9, 0, 0);
        for (int i = 0; i < 4; i++) {
            add(2, "Zed", day.withHour(8 + 2 * i), day.withHour(9 + 2 * i), JobStatus.CANCELLED);
        }
        Map<Long, Job> jobs = byId();
        for (String dir : new String[]{"asc", "desc"}) {
            List<Long> walk = ids(toArray(walkSize("sortBy=status&sortDir=" + dir, 2, null)));
            assertEquals(walk.size(), new HashSet<>(walk).size(), dir + ": each job once");
            assertEquals(jobs.keySet(), new HashSet<>(walk), dir + ": no job missing");
            assertOrdered("status", dir.equals("desc"), walk, jobs);
        }
    }
}