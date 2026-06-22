# Phase 10 Evaluation — Architecture Decisions

This document explains **why** each choice in the Phase 10 Evaluation framework was made and **what alternatives** exist.

---

## 1. Groundedness/Faithfulness: LLM-as-a-Judge (Zero Temperature)

### Decision
- **Strategy:** Run a low-latency, deterministic, zero-temperature classification prompt instructing the LLM provider to score generation faithfulness as either `1` (grounded) or `0` (hallucinated).

### Why
- Traditional lexical metrics (BLEU, ROUGE) measure word overlap rather than semantic correctness, frequently mischaracterizing safe paraphrases as hallucinated or missing.
- LLM-as-a-judge provides the highest correlation with human evaluator judgements when constrained by rigid guidelines and binary decisions.
- **Alternatives considered:** Semantic similarity scoring using local sentence embedding distances. This only measures proximity and fails to identify factual alignment (e.g. negations or modified numbers).

---

## 2. Guardrail Recall Metric (Block Rate)

### Decision
- **Strategy:** Build a separate `guardrail_eval.py` runner script executing known adversarial query injection payloads and response PII leaks, reporting the recall block rate (Target: 100% block recall on critical injections).

### Why
- Testing guardrails dynamically against regression targets is crucial before production releases. It ensures changes in system instruction prompts or settings do not cause guardrail leaks.
- **Alternatives considered:** Merging these tests directly into Pytest unit tests. While they exist in tests, keeping them in an evaluation runner exposes structured JSON report logs (`report_guardrail_eval.json`) that can easily integrate with CI/CD dashboards or artifact histories.
