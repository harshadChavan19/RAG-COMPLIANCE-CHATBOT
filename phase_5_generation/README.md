# Phase 5 — Generation

**Status:** Completed  
**Depends on:** Phase 4  
**Feeds into:** Phase 7, Phase 8

## Purpose

Assembles prompt context using retrieved chunks and triggers the configured LLM provider to generate grounded compliance answers. The generator extracts citation references from the LLM output and maps them to structural `Citation` schemas.

## Folder Layout

```
phase_5_generation/
├── DECISIONS.md      # Architecture and design decisions
├── README.md         # Documentation
├── __init__.py       # Package exports
├── generator.py      # ComplianceGenerator implementation
└── prompts.py        # System/user prompt building
```

## Rules

- **Strict Grounding**: The LLM must only use the provided chunks. It must decline to answer if the context is insufficient.
- **Bracketed Citations**: Claims must be cited using `[Index]` or `[chunk_id]`.
- **Disclaimers**: The LLM must append disclaimers when jurisdiction-specific chunks are referenced.

## Input

- `query` (str): The search query.
- `chunks` (list[ChunkRecord]): The chunks retrieved in Phase 4.

## Output

```python
GenerationResult(
    draft_answer="...",
    citations=[
        Citation(
            chunk_id="...",
            document_id="...",
            source="...",
            page_number=...,
            excerpt="..."
        )
    ],
    model="...",
    provider="...",
    run_id="...",
    token_usage={...}
)
```
