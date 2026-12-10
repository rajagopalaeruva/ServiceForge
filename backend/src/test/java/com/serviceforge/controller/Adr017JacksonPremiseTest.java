package com.serviceforge.controller;

import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.patch;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.fasterxml.jackson.databind.JsonMappingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.serviceforge.model.JobStatus;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.json.JsonTest;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.json.MappingJackson2HttpMessageConverter;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

/**
 * ADR-017 Confirmation (library premises) and the T-v3 observation. Built on a test-local probe
 * controller with the real ApiExceptionHandler and the Spring Boot ObjectMapper. The probe body class
 * holds status as an untyped value, as the ADR's Option A does.
 */
@JsonTest
class Adr017JacksonPremiseTest {

    static class UntypedBody {
        public Object status;
    }

    static class EnumBody {
        public JobStatus status;
    }

    static class StringBody {
        public String status;
    }

    @RestController
    static class Probe {
        @PatchMapping("/probe/{jobId}/status")
        ResponseEntity<Void> patch(@PathVariable Long jobId, @RequestBody UntypedBody body) {
            return ResponseEntity.noContent().build();
        }
    }

    @Autowired
    private ObjectMapper objectMapper;

    private MockMvc mvc() {
        return MockMvcBuilders.standaloneSetup(new Probe())
                .setControllerAdvice(new ApiExceptionHandler())
                .setMessageConverters(new MappingJackson2HttpMessageConverter(objectMapper))
                .build();
    }

    private MockHttpServletRequestBuilder request() {
        return patch("/probe/1/status");
    }

    @Test
    void ADR017_numberSelectsEnumByDefault() throws Exception {
        EnumBody one = objectMapper.readValue("{\"status\": 1}", EnumBody.class);
        assertEquals(JobStatus.COMPLETED, one.status);
    }

    @Test
    void ADR017_numberAndBooleanCoerceToStringField() throws Exception {
        assertEquals("5", objectMapper.readValue("{\"status\": 5}", StringBody.class).status);
        assertEquals("true", objectMapper.readValue("{\"status\": true}", StringBody.class).status);
        assertThrows(JsonMappingException.class,
                () -> objectMapper.readValue("{\"status\": []}", StringBody.class));
        assertThrows(JsonMappingException.class,
                () -> objectMapper.readValue("{\"status\": {}}", StringBody.class));
    }

    @Test
    void ADR017_unknownPropertiesAreIgnored() throws Exception {
        UntypedBody body = objectMapper.readValue(
                "{\"status\": \"COMPLETED\", \"extra\": 1}", UntypedBody.class);
        assertEquals("COMPLETED", body.status);
        mvc().perform(request().contentType(MediaType.APPLICATION_JSON)
                        .content("{\"status\": \"COMPLETED\", \"extra\": 1}"))
                .andExpect(status().isNoContent());
    }

    @Test
    void ADR017_emptyBodyIsRejectedAsUnreadable() throws Exception {
        for (MockHttpServletRequestBuilder builder : new MockHttpServletRequestBuilder[] {
                request().content(""),
                request().contentType(MediaType.APPLICATION_JSON).content("")}) {
            mvc().perform(builder)
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.message").value("Malformed request body"));
        }
    }

    @Test
    void ADR017_nullLiteralBodyIsRejectedAsUnreadable() throws Exception {
        mvc().perform(request().contentType(MediaType.APPLICATION_JSON).content("null"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value("Malformed request body"));
    }

    @Test
    void ADR017_nonObjectBodyIsRejectedAsUnreadable() throws Exception {
        for (String json : new String[] {"[]", "\"x\"", "5"}) {
            mvc().perform(request().contentType(MediaType.APPLICATION_JSON).content(json))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.message").value("Malformed request body"))
                    .andExpect(jsonPath("$.message").value(not(containsString("status"))));
        }
    }

    /** T-v3: records the observed status; asserts no status code. */
    @Test
    void ADR017_emptyBodyWithFormContentTypeIsObserved() throws Exception {
        MvcResult empty = mvc().perform(request()
                .contentType(MediaType.APPLICATION_FORM_URLENCODED).content("")).andReturn();
        MvcResult withBody = mvc().perform(request()
                .contentType(MediaType.APPLICATION_FORM_URLENCODED).content("status=COMPLETED")).andReturn();
        System.out.println("T-v3 OBSERVED empty body, form Content-Type: "
                + empty.getResponse().getStatus());
        System.out.println("T-v3 OBSERVED body status=COMPLETED, form Content-Type: "
                + withBody.getResponse().getStatus());
    }
}
