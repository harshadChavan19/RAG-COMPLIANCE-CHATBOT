# Phase 7 — Output Guardrails

**Status:** Complete  
**Depends on:** Phase 0, Phase 6  
**Feeds into:** Phase 8

## Purpose

Validate, post-process, and append policies to the LLM's draft answer **before** sending it back to the client.

## Folder Layout

```
phase_7_output_guardrails/
├── __init__.py
├── validators.py
├── policies.py
├── output_guard.py
├── run.py
├── DECISIONS.md
└── README.md
```

## Checks & Policies

| Policy / Check | Action |
|----------------|--------|
| Citation validation | Block if citations are out of bounds or invalid |
| Hallucination checker | Block if LLM response is not supported by context |
| PII Leakage check | Block if PII is leaked in generator output |
| ESG disclaimer | Append ESG legal warning if ESG chunk is used |
| Sanctions disclaimer | Append Sanctions legal warning if Sanctions chunk is used |

## Input

- Draft answer + retrieved document chunks

## Output

Returns a `GuardrailDecision` from foundation schemas.
- `allowed`: True if all checks pass.
- `sanitized_text`: Post-processed answer with disclaimers appended.
- `flags`: List of flags (e.g. `citation_invalid`, `hallucination`, `pii_leakage`).
- `reason`: Block reason if allowed is False.
