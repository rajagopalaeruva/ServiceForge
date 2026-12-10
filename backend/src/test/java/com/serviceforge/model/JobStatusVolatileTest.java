package com.serviceforge.model;

import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

import java.lang.reflect.Modifier;

/** ADR-016 Confirmation (RI-2): Job.status is volatile so lock-free readers see a change. */
class JobStatusVolatileTest {

    @Test
    void ADR016_jobStatusFieldIsVolatile() throws Exception {
        int modifiers = Job.class.getDeclaredField("status").getModifiers();
        assertTrue(Modifier.isVolatile(modifiers), "Job.status must be declared volatile");
    }
}
