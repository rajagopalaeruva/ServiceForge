package com.serviceforge;

import com.serviceforge.model.SlaCalculator;
import java.time.Clock;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/** The one production {@link Clock} bean (ADR-026): server local time. */
@Configuration
public class ClockConfig {

    @Bean
    public Clock clock() {
        return SlaCalculator.SYSTEM_CLOCK;
    }
}
