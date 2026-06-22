"""Document parsers for extracting text, pages, and metadata from various file formats."""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Any

import docx
import fitz  # PyMuPDF
import yaml

FRONT_MATTER_PATTERN = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def extract_front_matter(text: str) -> tuple[str, dict[str, Any]]:
    """Extract YAML front matter from document text if present."""
    match = FRONT_MATTER_PATTERN.match(text)
    if match:
        yaml_content = match.group(1)
        try:
            metadata = yaml.safe_load(yaml_content) or {}
            # Strip front matter from text
            body = text[match.end() :]
            return body, metadata
        except Exception:
            pass
    return text, {}


def parse_txt(file_path: Path) -> tuple[str, dict[str, Any], list[tuple[int, str]]]:
    """Parse TXT / markdown files and extract front-matter."""
    text = file_path.read_text(encoding="utf-8")
    body, metadata = extract_front_matter(text)
    return body, metadata, [(1, body)]


def parse_pdf(file_path: Path) -> tuple[str, dict[str, Any], list[tuple[int, str]]]:
    """Parse PDF files page by page using PyMuPDF."""
    doc = fitz.open(file_path)
    pages: list[tuple[int, str]] = []
    full_text_list: list[str] = []
    for i, page in enumerate(doc):
        page_num = i + 1
        page_text = page.get_text()
        pages.append((page_num, page_text))
        full_text_list.append(page_text)

    full_text = "\n".join(full_text_list)
    body, metadata = extract_front_matter(full_text)

    # Clean the front matter from the first page text if found
    if metadata and pages:
        first_page_text = pages[0][1]
        first_page_body, _ = extract_front_matter(first_page_text)
        pages[0] = (1, first_page_body)

    return body, metadata, pages


def parse_docx(file_path: Path) -> tuple[str, dict[str, Any], list[tuple[int, str]]]:
    """Parse Microsoft Word files."""
    doc = docx.Document(file_path)
    paragraphs = [p.text for p in doc.paragraphs]
    full_text = "\n".join(paragraphs)
    body, metadata = extract_front_matter(full_text)
    return body, metadata, [(1, body)]


def parse_csv(file_path: Path) -> tuple[str, dict[str, Any], list[tuple[int, str]]]:
    """Parse CSV files, serializing each row to semantic Key: Value pairs."""
    rows: list[str] = []
    with file_path.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row_str = " | ".join(
                f"{k.strip()}: {v.strip()}"
                for k, v in row.items()
                if k is not None and v is not None
            )
            rows.append(row_str)

    full_text = "\n\n".join(rows)
    return full_text, {}, [(1, full_text)]


def parse_document(file_path: Path) -> tuple[str, dict[str, Any], list[tuple[int, str]]]:
    """Route document to correct parser based on extension."""
    ext = file_path.suffix.lower()
    if ext in (".txt", ".md"):
        return parse_txt(file_path)
    elif ext == ".pdf":
        return parse_pdf(file_path)
    elif ext == ".docx":
        return parse_docx(file_path)
    elif ext == ".csv":
        return parse_csv(file_path)
    else:
        raise ValueError(f"Unsupported file extension: {ext}")
