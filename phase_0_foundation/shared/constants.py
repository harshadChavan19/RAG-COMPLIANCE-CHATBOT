"""Project-wide constants."""

from phase_0_foundation.schemas.models import ComplianceDomain

# Phases — used in logs, audit events, and trace spans
PHASE_FOUNDATION = "phase_0_foundation"
PHASE_INGESTION = "phase_1_ingestion"
PHASE_PROCESSING = "phase_2_processing"
PHASE_INDEXING = "phase_3_indexing"
PHASE_RETRIEVAL = "phase_4_retrieval"
PHASE_GENERATION = "phase_5_generation"
PHASE_INPUT_GUARDRAILS = "phase_6_input_guardrails"
PHASE_OUTPUT_GUARDRAILS = "phase_7_output_guardrails"
PHASE_ORCHESTRATION = "phase_8_orchestration"
PHASE_TELEMETRY = "phase_9_telemetry"
PHASE_EVALUATION = "phase_10_evaluation"

SUPPORTED_COMPLIANCE_DOMAINS = frozenset(ComplianceDomain)

# Supply-chain compliance keywords — used later by input guardrails (off-topic check)
COMPLIANCE_TOPIC_KEYWORDS = frozenset(
    {
        "compliance",
        "regulation",
        "regulatory",
        "audit",
        "sanction",
        "export",
        "import",
        "customs",
        "trade",
        "supplier",
        "vendor",
        "esg",
        "gdpr",
        "privacy",
        "sox",
        "iso",
        "due diligence",
        "conflict minerals",
        "modern slavery",
        "denied party",
        "hs code",
        "tariff",
    }
)
