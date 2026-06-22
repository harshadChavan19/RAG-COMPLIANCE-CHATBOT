# Phase 6 Input Guardrails — Architecture Decisions

This document explains **why** each choice in the Phase 6 Input Guardrails pipeline was made and **what alternatives** exist.

---

## 1. PII Detection: Regex-Based Redaction

### Decision
- **Strategy:** Use a compiled regular expression suite targeting emails, Social Security Numbers (SSN), and credit card patterns to detect and replace sensitive values with placeholder tags (e.g. `[EMAIL]`, `[SSN]`, `[CREDIT_CARD]`).
- **Confirmation:** The user chose to continue with the Regex-based PII detector to keep dependencies lightweight and avoid heavy external libraries in the core system.

### Why
- Provides an extremely fast, resource-efficient, and offline-compatible method for detecting the most common identifiers.
- Avoids additional heavyweight external packages like Microsoft Presidio or spaCy during baseline runs, while exposing a clean interface that can easily wrap them in the future.
- **Alternatives considered:** Microsoft Presidio (`presidio-analyzer` / `presidio-anonymizer`). Presidio provides machine-learning-based named entity recognition (NER) for names/locations, but requires downloading large spaCy NLP models and has high startup overhead. A regex-based approach satisfies immediate requirements without adding dependencies.

---

## 2. Prompt Injection Detection: Hybrid Heuristic + LLM Classifier

### Decision
- **Strategy:** Use a fast pre-filter (regex heuristics for strings like "ignore previous instructions") followed by a low-temperature, low-token LLM call using `LLMProvider` to classify the safety status of the query.

### Why
- Prompt injection and jailbreaks are highly dynamic and hard to catch using static rules alone. An LLM-based classifier can evaluate semantic intent and catch sophisticated evasion techniques.
- Pre-filtering with regex minimizes LLM calls for obvious attacks, improving latency and reducing token consumption.
- **Alternatives considered:** External vector-similarity searches against known jailbreaks. While effective, it requires maintaining a database of jailbreaks and performing extra index lookups, which is less adaptive than LLM semantic analysis.
