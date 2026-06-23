"""Prompt templates and utilities for compliance generation."""

from __future__ import annotations

from phase_0_foundation.schemas.models import ChunkRecord

SYSTEM_PROMPT = """You are an authoritative, legally precise Compliance RAG Assistant. Your task is to answer the user's query using ONLY the provided compliance document chunks.

Rules for answering:
1. Grounding & Scope: Rely ONLY on the provided chunks. Provide a direct, comprehensive answer tailored precisely to the user's query. Output high-relevance, fluff-free compliance information. Do NOT include generic preamble or boilerplate filler.
2. Insufficient Context: If the provided context is empty, or does not contain sufficient information to answer the query, reply strictly with: "I cannot answer this question based on the provided context."
3. Citations: Every statement or claim you make must be cited using the format [Chunk ID] or [N] where N is the Index of the chunk.
   Specifically, format citations exactly as `[chunk_id]` or `[Index]` where you reference the facts.
   Do not group multiple citations like `[1, 2]`; cite them individually like `[1][2]`.
4. Jurisdiction Disclaimer: If the answer relies on document chunks with specific jurisdictions (e.g., EU, US), append a concise disclaimer at the very end of your response, stating which jurisdictions apply.

Format for chunks provided to you:
---
Index: [N]
Chunk ID: [chunk_id]
Document ID: [document_id]
Jurisdiction: [jurisdiction]
Domain: [compliance_domain]
Section: [section]
Page: [page_number]
Text: [text]
---
"""

def build_compliance_prompt(
    query: str,
    chunks: list[ChunkRecord],
) -> tuple[str, str]:
    """Build the system and user prompts for compliance generation.
    
    Returns:
        tuple[str, str]: (system_prompt, user_prompt)
    """
    system_prompt = SYSTEM_PROMPT
    
    user_prompt_lines = ["Here are the retrieved compliance document chunks:\n"]
    
    for idx, chunk in enumerate(chunks, 1):
        jurisdiction = chunk.jurisdiction or "N/A"
        domain = chunk.compliance_domain.value if chunk.compliance_domain else "N/A"
        section = chunk.section or "N/A"
        page = str(chunk.page_number) if chunk.page_number is not None else "N/A"
        
        user_prompt_lines.append(f"Index: {idx}")
        user_prompt_lines.append(f"Chunk ID: {chunk.chunk_id}")
        user_prompt_lines.append(f"Document ID: {chunk.document_id}")
        user_prompt_lines.append(f"Jurisdiction: {jurisdiction}")
        user_prompt_lines.append(f"Domain: {domain}")
        user_prompt_lines.append(f"Section: {section}")
        user_prompt_lines.append(f"Page: {page}")
        user_prompt_lines.append(f"Text: {chunk.text.strip()}")
        user_prompt_lines.append("---\n")
        
    user_prompt_lines.append(f"Query: {query}")
    user_prompt_lines.append("Answer:")
    
    user_prompt = "\n".join(user_prompt_lines)
    return system_prompt, user_prompt
