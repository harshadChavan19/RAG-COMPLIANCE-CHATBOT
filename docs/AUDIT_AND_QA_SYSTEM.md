# Code Audit History & QA System

This document tracks major code audits and explains the rationale behind the automated Quality Assurance (QA) system implemented for this project.

## 1. Audit Fixes History (June 2026 Audit)

After completing Phase 0 through Phase 3, a comprehensive audit was performed across all 55+ files. The following issues were identified and fixed. If any regressions occur, refer to these fixes.

### Critical Fixes
*   **`TYPE_CHECKMixin` Typo:** In `phase_3_indexing/embedders.py`, there was a typo (`from typing import TYPE_CHECKMixin` instead of `TYPE_CHECKING`). This broke all imports from Phase 3. Fixed to `TYPE_CHECKING`.
*   **Missing `__init__.py`:** Phases 1, 2, and 3 were missing `__init__.py` files, which could cause import failures depending on the Python environment (especially during `pip install`). Added `__init__.py` to all phase directories and sub-packages.

### High Priority Fixes
*   **Packaging Issue:** `pyproject.toml` only included `phase_0_foundation*` under `[tool.setuptools.packages.find]`. This meant `pip install -e .` would skip phases 1-3. Fixed by explicitly including all implemented phases.
*   **Dead Error Handling:** In `bootstrap.py`, a `try/except Exception` block was wrapping `raise SystemExit`. Since `SystemExit` inherits from `BaseException` (not `Exception`), the error handling was dead code. Fixed by cleanly separating exception types.
*   **Deprecated Datetime:** In `test_phase_2_processing.py`, `datetime.utcnow()` was used (deprecated in Python 3.12+). Replaced with timezone-aware `datetime.now(timezone.utc)`.
*   **Unused Imports:** Removed unused `dataclass, field` imports from `providers/__init__.py`.

### Medium / Low Fixes
*   **Schema Exports:** `IndexManifestEntry` was missing from `schemas/__init__.py` exports. Added it for consistency.
*   **Dead Code:** Removed a dead `findall` loop in `phase_2_processing/enrichers.py` that was superseded by a `finditer` block right below it.
*   **Documentation Sync:** Updated READMEs in phases 1, 2, and 3 to reflect the actual flat folder layouts and correct phase statuses (e.g., Phase 3 updated to "Complete").
*   **JSON Schema Contracts:** Added missing JSON Schema contracts (`processing_manifest.schema.json` and `index_manifest.schema.json`) to `phase_0_foundation/contracts/`.
*   **Gitignore / Architecture Docs:** Added `data/chroma/` and `data/source_docs/` to `.gitignore`. Updated `docs/ARCHITECTURE.md` to accurately reflect the actual technology stack (e.g., Gemini + sentence-transformers instead of OpenAI).

---

## 2. The QA Validation System (`scripts/qa_phase_check.py`)

To prevent the accumulation of inconsistencies (like missing `__init__.py` files, outdated README layouts, or forgotten schema contracts), we implemented a custom Python script: `scripts/qa_phase_check.py`.

### Why We Chose a Custom Python QA Script
Instead of relying solely on heavy external CI/CD tools (like SonarQube) or static linters (like flake8/ruff, which only check syntax), we built a domain-specific QA checker. This script understands the *architectural rules* of this specific project (e.g., "Every phase must have a DECISIONS.md", "The README layout must match the actual file structure").

### Pros
1.  **Domain-Specific Checks:** It validates logic specific to our RAG chatbot architecture. For example, it cross-references the directory layout documented in a `README.md` with the *actual* files on disk.
2.  **Zero Configuration Overhead:** It runs instantly locally without needing Docker, CI/CD pipelines, or external SaaS integrations.
3.  **Catches "Silent" Degradation:** It catches things standard linters miss, such as missing `__init__.py` files, forgotten Pytest files, or missing JSON Schema contracts.
4.  **Developer Experience:** Running `python scripts/qa_phase_check.py` provides immediate, structured feedback with clear ✅ and ❌ icons.

### Cons
1.  **Maintenance:** The script is custom code. If the project's architectural rules change (e.g., we stop using JSON Schema contracts), the QA script must be updated alongside the code.
2.  **Not a Replacement for Linters/Tests:** It does not replace `pytest` (functional testing) or `ruff`/`mypy` (linting/type checking). It is an *additional* layer focused on structural and architectural hygiene.
3.  **Limited Scope:** It only checks the rules explicitly programmed into it. It won't automatically catch complex logic bugs or memory leaks.

### How to Use
Run the QA checker after completing any phase:

```powershell
# Check all implemented phases
python scripts/qa_phase_check.py

# Check a specific phase (e.g., Phase 3) with verbose output
python scripts/qa_phase_check.py --phase 3 --verbose
```
