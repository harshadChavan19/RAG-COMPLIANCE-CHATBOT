"""CLI entry point for running Phase 6 input guardrails."""

from __future__ import annotations

import argparse
import sys

from phase_0_foundation.config.settings import get_settings
from phase_0_foundation.providers.factory import get_llm_provider
from phase_0_foundation.shared.logging import configure_logging, get_logger
from phase_6_input_guardrails.pii_detector import PIIDetector
from phase_6_input_guardrails.classifiers import PromptInjectionClassifier
from phase_6_input_guardrails.input_guard import InputGuard


def main() -> int:
    settings = get_settings()
    configure_logging(settings)
    logger = get_logger(__name__)

    parser = argparse.ArgumentParser(
        description="Verify input guardrails (PII redaction and prompt injection classification) on a query."
    )
    parser.add_argument(
        "--query",
        type=str,
        required=True,
        help="The query to run input guardrails on",
    )
    args = parser.parse_args()

    try:
        # Try to initialize LLM provider (might fall back to default or mock if not configured)
        llm_provider = None
        try:
            llm_provider = get_llm_provider(settings)
        except Exception as e:
            logger.warning("Could not initialize LLM provider, prompt injection will use heuristics only", error=str(e))

        pii_detector = PIIDetector()
        injection_classifier = PromptInjectionClassifier(llm_provider=llm_provider)
        input_guard = InputGuard(pii_detector=pii_detector, injection_classifier=injection_classifier)

        logger.info("Running input guardrails CLI", query=args.query)
        decision = input_guard.validate(args.query)

        print("\n=== Input Guardrails Results ===")
        print(f"Allowed: {decision.allowed}")
        print(f"Flags: {[f.value for f in decision.flags]}")
        print(f"Reason: {decision.reason}")
        print(f"Sanitized Text: {decision.sanitized_text}")
        print("=" * 30)

    except Exception as e:
        logger.exception("Failed to run input guardrails CLI", error=str(e))
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
