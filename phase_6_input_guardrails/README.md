# Phase 6 — Input Guardrails

**Status:** Complete  
**Depends on:** Phase 0  
**Feeds into:** Phase 4 (if allowed), Phase 8

## Purpose

Validate, sanitize, and block user queries **before** retrieval and generation.

## Folder Layout

```
phase_6_input_guardrails/
├── __init__.py
├── pii_detector.py
├── classifiers.py
├── input_guard.py
├── run.py
├── DECISIONS.md
└── README.md
```

## Checks

| Check | Block / Redact / Allow |
|-------|------------------------|
| Prompt injection | Block |
| Jailbreak attempts | Block |
| PII (SSN, CC, email) | Redact |
| Query length | Block if > 4000 chars |

## Input

- Raw user query

## Output

Returns a `GuardrailDecision` from foundation schemas:
- `allowed`: Whether the query is allowed to proceed.
- `sanitized_text`: Redacted/sanitized query.
- `flags`: List of flags (e.g. `pii_detected`, `prompt_injection`).
- `reason`: Block reason if allowed is False.
