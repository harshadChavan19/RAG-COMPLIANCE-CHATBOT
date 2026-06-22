# Phase 7 Output Guardrails — Architecture Decisions

This document explains **why** each choice in the Phase 7 Output Guardrails pipeline was made and **what alternatives** exist.

---

## 1. Citation Validation Strategy: Semantic Alignment and Index Match

### Decision
- **Strategy:** Verify bracketed numbers or IDs in the generated text (like `[1]`, `[chunk_abc]`) against the indices and `chunk_id` values of the actual retrieved chunks. If any citation references an out-of-bounds index or an unknown chunk ID, the check fails, the output is blocked, and the `GuardrailFlag.CITATION_INVALID` is added.

### Why
- Correct citations are crucial for transparency and regulatory compliance. An LLM generating hallucinated source links can cause a compliance breach or direct human reviewers to the wrong guidance.
- **Alternatives considered:** We could attempt to dynamically replace invalid citations with the closest matching chunk. However, this could lead to incorrect source mapping. Blocking the response and reporting the error forces a retry or alerts the operator to a generator malfunction.

---

## 2. Hallucination Detection Strategy: LLM-based Grounding Verification

### Decision
- **Strategy:** Use an LLM-based auditor running a deterministic, zero-temperature classification prompt to decide whether the draft answer is fully supported by the provided chunks. If unsupported claims are found, the output is blocked, and the `GuardrailFlag.HALLUCINATION` is added.

### Why
- Semantic checks like BLEU/ROUGE or NLI model scores (Natural Language Inference) are often not sensitive enough to capture small, critical discrepancies (e.g., swapping a "must" with a "may" or misstating numbers). LLMs are exceptionally good at finding these mismatches when prompted as a strict auditor.
- **Alternatives considered:** NLI models (like DeBERTa). These models are fast but are hard to deploy locally without PyTorch/HuggingFace dependencies and can struggle with complex corporate compliance domain contexts.

---

## 3. Policy Applications: Chunk-Domain-Based Legal Disclaimer Appending

### Decision
- **Strategy:** Inspect the `compliance_domain` fields of the retrieved chunks. If they match domains requiring legal warnings (specifically `esg` and `sanctions`), append a static, standardized disclaimer warning.

### Why
- Provides an automated, rules-based compliance safety net that ensures legal disclaimers are reliably appended without relying on the generator LLM to remember to output them.
- **Alternatives considered:** Prompting the generator LLM to write the disclaimers directly. This is unreliable because LLMs frequently forget to include standard text under varying prompt formulations or temperatures.
