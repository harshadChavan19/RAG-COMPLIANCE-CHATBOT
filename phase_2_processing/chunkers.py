"""Chunking algorithms to segment document text into retrieval-friendly sizes."""

from __future__ import annotations

from typing import Any
from phase_0_foundation.schemas.models import ChunkRecord, ComplianceDomain
from phase_0_foundation.shared.ids import new_chunk_id


def chunk_text_recursive(
    text: str, chunk_size: int, chunk_overlap: int
) -> list[str]:
    """Recursively split text into chunks respecting paragraphs and sentences."""
    paragraphs = text.split("\n\n")
    chunks: list[str] = []
    current_chunk: list[str] = []
    current_len = 0

    for para in paragraphs:
        para_clean = para.strip()
        if not para_clean:
            continue

        para_len = len(para_clean)

        # If a single paragraph exceeds chunk size, split it by line
        if para_len > chunk_size:
            # Flush current chunk
            if current_chunk:
                chunks.append("\n\n".join(current_chunk))
                current_chunk = []
                current_len = 0

            lines = para_clean.split("\n")
            for line in lines:
                line_clean = line.strip()
                if not line_clean:
                    continue

                if len(line_clean) > chunk_size:
                    # Hard split by space/words
                    words = line_clean.split(" ")
                    word_chunk: list[str] = []
                    word_len = 0
                    for word in words:
                        if word_len + len(word) + 1 > chunk_size:
                            chunks.append(" ".join(word_chunk))
                            # Apply overlap
                            overlap_words: list[str] = []
                            overlap_len = 0
                            for w in reversed(word_chunk):
                                if overlap_len + len(w) + 1 < chunk_overlap:
                                    overlap_words.insert(0, w)
                                    overlap_len += len(w) + 1
                                else:
                                    break
                            word_chunk = overlap_words
                            word_len = overlap_len
                        word_chunk.append(word)
                        word_len += len(word) + 1
                    if word_chunk:
                        chunks.append(" ".join(word_chunk))
                else:
                    if current_len + len(line_clean) + 2 > chunk_size:
                        chunks.append("\n".join(current_chunk))
                        # Maintain overlap of one paragraph/line if it fits
                        if current_chunk and len(current_chunk[-1]) < chunk_overlap:
                            current_chunk = [current_chunk[-1], line_clean]
                            current_len = len(current_chunk[0]) + len(line_clean) + 1
                        else:
                            current_chunk = [line_clean]
                            current_len = len(line_clean)
                    else:
                        current_chunk.append(line_clean)
                        current_len += len(line_clean) + 1
            if current_chunk:
                chunks.append("\n".join(current_chunk))
                current_chunk = []
                current_len = 0
        else:
            if current_len + para_len + 2 > chunk_size:
                chunks.append("\n\n".join(current_chunk))
                # Maintain overlap of paragraphs
                overlap_paras: list[str] = []
                overlap_len = 0
                for p in reversed(current_chunk):
                    if overlap_len + len(p) + 2 < chunk_overlap:
                        overlap_paras.insert(0, p)
                        overlap_len += len(p) + 2
                    else:
                        break
                current_chunk = overlap_paras
                current_len = overlap_len

            current_chunk.append(para_clean)
            current_len += para_len + 2

    if current_chunk:
        chunks.append("\n\n".join(current_chunk))

    return chunks


def build_chunks(
    document_id: str,
    tenant_id: str,
    pages: list[tuple[int, str]],
    is_csv: bool,
    chunk_size: int,
    chunk_overlap: int,
    compliance_domain: ComplianceDomain,
    jurisdiction: str | None,
    document_type: str | None,
) -> list[ChunkRecord]:
    """Segment parsed document page-by-page and build ChunkRecord objects."""
    chunk_records: list[ChunkRecord] = []

    for page_num, page_text in pages:
        if is_csv:
            # CSV: Treat every row (separated by \n\n) as its own self-contained chunk
            rows = [r.strip() for r in page_text.split("\n\n") if r.strip()]
            for row in rows:
                chunk_records.append(
                    ChunkRecord(
                        chunk_id=new_chunk_id(),
                        document_id=document_id,
                        tenant_id=tenant_id,
                        text=row,
                        compliance_domain=compliance_domain,
                        jurisdiction=jurisdiction,
                        document_type=document_type,
                        page_number=page_num,
                    )
                )
        else:
            # Regular text/PDF chunking
            chunks = chunk_text_recursive(page_text, chunk_size, chunk_overlap)
            for chunk in chunks:
                chunk_records.append(
                    ChunkRecord(
                        chunk_id=new_chunk_id(),
                        document_id=document_id,
                        tenant_id=tenant_id,
                        text=chunk,
                        compliance_domain=compliance_domain,
                        jurisdiction=jurisdiction,
                        document_type=document_type,
                        page_number=page_num,
                    )
                )

    return chunk_records
