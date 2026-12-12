package com.serviceforge.controller;

import com.serviceforge.model.JobStatus;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * Feature 5, T-11: observations that gate nothing (NFR-4, ADR-019 probe, ADR-018 DR-11).
 * Values are printed with the prefix OBS-T11. Nothing here asserts a timing, a race result or a status code.
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class Feature5ObservationsTest extends Feature5HttpSupport {

    @Test
    void F5_NFR_4_timedListRequestIsRecordedNotAsserted() throws Exception {
        get(null); // warm-up, not recorded
        long t0 = System.nanoTime();
        Reply r = get(null);
        long ms = (System.nanoTime() - t0) / 1_000_000;
        System.out.println("OBS-T11 NFR-4 GET /api/jobs status=" + r.status() + " elapsedMs=" + ms
                + " (target under 1000, not asserted)");
    }

    @Test
    void ADR019_concurrentCreateAndListProbeRecordsExceptionsOnly() {
        List<String> problems = new CopyOnWriteArrayList<>();
        AtomicBoolean done = new AtomicBoolean(false);
        int created = 0;
        int[] reads = new int[2];
        Thread reader = new Thread(() -> {
            try {
                while (!done.get()) {
                    for (int k = 0; k < 2; k++) {
                        Reply r = get(k == 0 ? "size=100" : "size=100&sortBy=status");
                        reads[k]++;
                        if (r.status() != 200) {
                            problems.add("query#" + k + " status=" + r.status() + " body=" + abbreviate(r.body()));
                        }
                    }
                }
            } catch (Throwable t) {
                problems.add("reader " + t);
            }
        });
        reader.start();
        try {
            // technician 5, one job per day in a far-future year (RV-65: cannot overlap any window an existing test books)
            LocalDateTime base = LocalDateTime.of(2095, 1, 1, 9, 0);
            for (int i = 0; i < 300; i++) {
                newJob(5L, "ADR019 probe " + i, base.plusDays(i), i % 2 == 0 ? JobStatus.SCHEDULED : JobStatus.COMPLETED);
                created++;
            }
        } catch (Throwable t) {
            problems.add("writer " + t);
        } finally {
            done.set(true);
        }
        try {
            reader.join(60_000);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
        System.out.println("OBS-T11 ADR-019 probe: jobsCreated=" + created + " readsPlain=" + reads[0]
                + " readsSortByStatus=" + reads[1] + " problems=" + problems.size());
        for (String p : problems) {
            System.out.println("OBS-T11 ADR-019 probe problem: " + p);
        }
    }

    @Test
    void ADR018_DR11_containerLevelQueryTextIsRecordedNotAsserted() {
        record(">>> %zz", "/api/jobs?status=%zz".getBytes(StandardCharsets.ISO_8859_1));
        record("trailing %", "/api/jobs?size=5%".getBytes(StandardCharsets.ISO_8859_1));
        byte[] prefix = "/api/jobs?status=".getBytes(StandardCharsets.ISO_8859_1);
        byte[] target = new byte[prefix.length + 3];
        System.arraycopy(prefix, 0, target, 0, prefix.length);
        target[prefix.length] = (byte) 0xC3;
        target[prefix.length + 1] = (byte) 0x28;
        target[prefix.length + 2] = (byte) 'x';
        record("raw invalid UTF-8 bytes C3 28", target);
        record("percent-encoded invalid UTF-8 %C3%28", "/api/jobs?status=%C3%28".getBytes(StandardCharsets.ISO_8859_1));
        record("percent-encoded invalid UTF-8 %FF", "/api/jobs?sortBy=%FF".getBytes(StandardCharsets.ISO_8859_1));
    }

    private void record(String label, byte[] requestTarget) {
        try (Socket s = new Socket("localhost", port)) {
            s.setSoTimeout(10_000);
            OutputStream out = s.getOutputStream();
            ByteArrayOutputStream req = new ByteArrayOutputStream();
            req.write("GET ".getBytes(StandardCharsets.ISO_8859_1));
            req.write(requestTarget);
            req.write((" HTTP/1.1\r\nHost: localhost:" + port + "\r\nConnection: close\r\n\r\n")
                    .getBytes(StandardCharsets.ISO_8859_1));
            out.write(req.toByteArray());
            out.flush();
            InputStream in = s.getInputStream();
            ByteArrayOutputStream resp = new ByteArrayOutputStream();
            byte[] buf = new byte[4096];
            int n;
            try {
                while ((n = in.read(buf)) > 0) {
                    resp.write(buf, 0, n);
                }
            } catch (java.net.SocketTimeoutException e) {
                // keep what was read
            }
            String text = resp.toString(StandardCharsets.UTF_8);
            int cut = text.indexOf("\r\n\r\n");
            String head = cut >= 0 ? text.substring(0, cut) : text;
            String body = cut >= 0 ? text.substring(cut + 4) : "";
            String statusLine = head.lines().findFirst().orElse("(none)");
            System.out.println("OBS-T11 DR-11 [" + label + "] statusLine=" + statusLine + " body=" + abbreviate(body));
        } catch (Throwable t) {
            System.out.println("OBS-T11 DR-11 [" + label + "] could not send/read: " + t);
        }
    }

    private static String abbreviate(String s) {
        String one = s == null ? "" : s.replace("\r", " ").replace("\n", " ");
        return one.length() > 300 ? one.substring(0, 300) + "..." : one;
    }
}