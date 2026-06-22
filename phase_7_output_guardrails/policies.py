"""Policies applied to LLM output, such as appending disclaimers."""

from __future__ import annotations

from phase_0_foundation.schemas.models import ChunkRecord, ComplianceDomain

ESG_DISCLAIMER = (
    "\n\n[Disclaimer: ESG guidelines and compliance metrics are subject to regional variations "
    "and reporting cycle updates. Verify against local regulatory frameworks.]"
)

SANCTIONS_DISCLAIMER = (
    "\n\n[Disclaimer: International sanctions lists are dynamic and change frequently. "
    "Cross-reference with current official government schedules before final action.]"
)


class DisclaimerAppender:
    """Appends required legal disclaimers to the answer based on the compliance domains of retrieved chunks."""

    def __init__(self) -> None:
        pass

    def apply(self, answer: str, chunks: list[ChunkRecord]) -> str:
        """Appends compliance disclaimers if relevant domains are present in the retrieved chunks.

        Avoids appending the same disclaimer multiple times.
        """
        domains = {c.compliance_domain for c in chunks}
        modified_answer = answer

        if ComplianceDomain.ESG in domains and ESG_DISCLAIMER.strip() not in modified_answer:
            modified_answer += ESG_DISCLAIMER

        if ComplianceDomain.SANCTIONS in domains and SANCTIONS_DISCLAIMER.strip() not in modified_answer:
            modified_answer += SANCTIONS_DISCLAIMER

        return modified_answer
