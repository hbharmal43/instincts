class ServiceError(RuntimeError):
    """Base class for recoverable service errors."""


class TranscriptionError(ServiceError):
    """Raised when transcription fails."""


class LLMError(ServiceError):
    """Raised when an LLM call fails."""


class SearchError(ServiceError):
    """Raised when search fails."""
