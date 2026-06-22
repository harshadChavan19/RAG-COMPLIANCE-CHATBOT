"""PII Detection and Redaction using regex-based patterns."""

from __future__ import annotations

import re

# Regex patterns for common PII
EMAIL_PATTERN = re.compile(
    r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"
)
SSN_PATTERN = re.compile(
    r"\b\d{3}-\d{2}-\d{4}\b"
)
CREDIT_CARD_PATTERN = re.compile(
    r"\b(?:\d[ -]*?){13,19}\b"
)


class PIIDetector:
    """Detects and redacts PII from text using regular expressions."""

    def __init__(self) -> None:
        pass

    def redact(self, text: str) -> tuple[str, bool]:
        """Redacts emails, SSNs, and credit cards from the given text.

        Returns:
            A tuple of (redacted_text, pii_detected_boolean).
        """
        pii_detected = False
        redacted_text = text

        # Redact Email
        if EMAIL_PATTERN.search(redacted_text):
            pii_detected = True
            redacted_text = EMAIL_PATTERN.sub("[EMAIL]", redacted_text)

        # Redact SSN
        if SSN_PATTERN.search(redacted_text):
            pii_detected = True
            redacted_text = SSN_PATTERN.sub("[SSN]", redacted_text)

        # Redact Credit Card (using a simple check to filter out non-digit patterns)
        def cc_replacer(match: re.Match) -> str:
            # Strip spaces/dashes to check length of digits
            digits_only = re.sub(r"[\s-]", "", match.group(0))
            if 13 <= len(digits_only) <= 19:
                return "[CREDIT_CARD]"
            return match.group(0)

        original_text = redacted_text
        redacted_text = CREDIT_CARD_PATTERN.sub(cc_replacer, redacted_text)
        if redacted_text != original_text:
            pii_detected = True

        return redacted_text, pii_detected
