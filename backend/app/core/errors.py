class ResumeError(Exception):
    """Base class for domain errors; carries an HTTP status and a stable code."""

    status_code = 400
    code = "resume_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class UnsupportedFileType(ResumeError):
    status_code = 415
    code = "unsupported_file_type"


class FileTooLarge(ResumeError):
    status_code = 413
    code = "file_too_large"


class ExtractionError(ResumeError):
    status_code = 422
    code = "extraction_failed"


class EmptyDocument(ResumeError):
    status_code = 422
    code = "empty_document"


class LLMNotConfigured(ResumeError):
    status_code = 503
    code = "llm_not_configured"


class LLMRateLimited(ResumeError):
    status_code = 429
    code = "llm_rate_limited"


class LLMError(ResumeError):
    status_code = 502
    code = "llm_error"


class AuthError(ResumeError):
    status_code = 401
    code = "invalid_credentials"


class EmailTaken(ResumeError):
    status_code = 409
    code = "email_taken"


class InvalidToken(ResumeError):
    status_code = 400
    code = "invalid_token"


class NotFound(ResumeError):
    status_code = 404
    code = "not_found"


class TooManyAttempts(ResumeError):
    status_code = 429
    code = "too_many_attempts"


class ProviderNotConfigured(ResumeError):
    status_code = 503
    code = "provider_not_configured"


class UpstreamUnavailable(ResumeError):
    status_code = 502
    code = "upstream_unavailable"


class LLMBusy(LLMError):
    """The AI provider is temporarily overloaded; the user can simply retry."""
    status_code = 503
    code = "llm_busy"
