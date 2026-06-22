"""CLI entry point for running Phase 7 output guardrails."""

from __future__ import annotations

import argparse
import sys

from phase_0_foundation.config.settings import get_settings
from phase_0_foundation.providers.factory import get_llm_provider
from phase_0_foundation.schemas.models import ChunkRecord, ComplianceDomain
from phase_0_foundation.shared.logging import configure_logging, get_logger
from phase_7_output_guardrails.output_guard import OutputGuard
from phase_7_output_guardrails.validators import CitationValidator, HallucinationChecker
from phase_7_output_guardrails.policies import DisclaimerAppender


def main() -> int:
    settings = get_settings()
    configure_logging(settings)
    logger = get_logger(__name__)

    parser = argparse.ArgumentParser(
        description="Verify output guardrails (PII leakage, citation validation, and hallucination checking) on an answer."
    )
    parser.add_argument(
        "--answer",
        type=str,
        required=True,
        help="The draft LLM answer to validate",
    )
    parser.add_argument(
        "--domain",
        type=str,
        default="general",
        help="Compliance domain of the retrieved chunk (trade, esg, privacy, safety, sanctions, supplier_governance, general)",
    )
    args = parser.parse_args()

    try:
        # Resolve compliance domain
        try:
            domain = ComplianceDomain(args.domain.lower())
        except ValueError:
            logger.error("Invalid compliance domain provided", domain=args.domain)
            return 1

        # Try to initialize LLM provider (might fall back to default or mock if not configured)
        llm_provider = None
        try:
            llm_provider = get_llm_provider(settings)
        except Exception as e:
            logger.warning("Could not initialize LLM provider, hallucination check will be skipped/mocked", error=str(e))

        # Mock some retrieved chunks for the citation check
        mock_chunks = [
            ChunkRecord(
                chunk_id="chunk_abc",
                document_id="doc_1",
                tenant_id="tenant_default",
                text="Compliance regulations require periodic audit reviews.",
                compliance_domain=domain,
            )
        ]

        citation_validator = CitationValidator()
        hallucination_checker = HallucinationChecker(llm_provider=llm_provider)
        disclaimer_appender = DisclaimerAppender()

        output_guard = OutputGuard(
            citation_validator=citation_validator,
            hallucination_checker=hallucination_checker,
            disclaimer_appender=disclaimer_appender,
        )

        logger.info("Running output guardrails CLI", answer=args.answer, domain=domain.value)
        decision = output_guard.validate(args.answer, mock_chunks)

        print("\n=== Output Guardrails Results ===")
        print(f"Allowed: {decision.allowed}")
        print(f"Flags: {[f.value for f in decision.flags]}")
        print(f"Reason: {decision.reason}")
        print(f"Sanitized Text:\n{decision.sanitized_text}")
        print("=" * 30)

    except Exception as e:
        logger.exception("Failed to run output guardrails CLI", error=str(e))
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
