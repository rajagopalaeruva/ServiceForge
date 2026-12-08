package com.serviceforge.exception;

/**
 * Signals that a request is well-formed but violates a business input rule (for example an end time
 * that is not after the start time). Mapped centrally to 400 with an ApiError body by
 * ApiExceptionHandler (ADR-004, pipeline/rules/api-error-contract.md). The message is returned to
 * the client, so it names the field or rule and nothing internal.
 */
public class InvalidRequestException extends RuntimeException {

    public InvalidRequestException(String message) {
        super(message);
    }
}
