"""Domain-specific exceptions for clear error handling across phases."""


class RAGComplianceError(Exception):
    """Base exception for this project."""


class ConfigurationError(RAGComplianceError):
    """Invalid or missing configuration."""


class TenantNotFoundError(RAGComplianceError):
    """Requested tenant profile does not exist."""


class ProviderError(RAGComplianceError):
    """LLM or embedding provider failure."""


class GuardrailBlockedError(RAGComplianceError):
    """Request blocked by input or output guardrails."""

    def __init__(self, reason: str, flags: list[str] | None = None):
        super().__init__(reason)
        self.reason = reason
        self.flags = flags or []
