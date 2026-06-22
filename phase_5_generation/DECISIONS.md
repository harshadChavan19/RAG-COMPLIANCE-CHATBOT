# Phase 5 Generation — Architecture Decisions

This document explains **why** each choice in the Phase 5 Generation pipeline was made and **what alternatives** exist.

---

## 1. Grounding Strategy: Strict Prompt-Enforced Constraints

### Decision
- **Strategy:** Instruct the LLM via system instructions to answer *only* from the provided document chunks. If context is insufficient, return a standardized fallback string (`"I cannot answer this question based on the provided context."`).
- **Citations:** Instruct the LLM to include bracketed identifiers (e.g. `[1]`, `[chunk_xyz]`) to map claims to their underlying source document chunks.

### Why
- Regulatory compliance requires zero tolerance for hallucinations. If an LLM uses external knowledge, it could generate outdated or inaccurate compliance advice.
- Direct bracketed citation allows downstream validators (Phase 7 Output Guardrails) and client interfaces to verify claims, preventing citation drift.
- **Alternatives considered:** We considered asking the LLM to output structured JSON with citations. However, structured JSON outputs from LLMs often fail schema validations or contain truncated answers. Text generation with regex-parsed citations is more robust and natural for the model.

---

## 2. LLM Provider Interface: Protocol-Based Adapter pattern

### Decision
- **Strategy:** Utilize a clean `Protocol`-based interface `LLMProvider` which is implemented by concrete adapters (e.g. `GeminiProvider` or `GrokProvider`).

### Why
- Prevents coupling the generation logic to specific SDKs like Google Generative AI or xAI.
- Enables seamless switching of providers in development, testing, and production (via environment variables) without changing any Phase 5 code.
- **Alternatives considered:** Direct API calls to LLM SDKs inside Phase 5. This would result in code duplication and make mocking / unit testing the LLM generation step extremely complex.
