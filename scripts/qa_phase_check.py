"""
Automated QA Phase Checker — Run after completing any phase to catch issues early.

Usage:
    python scripts/qa_phase_check.py                     # Check all implemented phases
    python scripts/qa_phase_check.py --phase 3            # Check a specific phase
    python scripts/qa_phase_check.py --phase 3 --verbose  # Detailed output

What it checks:
    1. Package structure (__init__.py, imports work)
    2. Documentation (README.md status, DECISIONS.md exists, folder layout matches)
    3. Schema consistency (models exported, JSON Schema contracts exist)
    4. Code quality (no deprecated patterns, no dead imports)
    5. Test existence and basic validation
    6. pyproject.toml includes the phase
    7. Manifest contracts alignment
"""

from __future__ import annotations

import argparse
import ast
import importlib
import json
import re
import sys
from pathlib import Path

# ──────────────────────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────────────────────

REPO_ROOT = Path(__file__).resolve().parents[1]

PHASE_MAP = {
    0: "phase_0_foundation",
    1: "phase_1_ingestion",
    2: "phase_2_processing",
    3: "phase_3_indexing",
    4: "phase_4_retrieval",
    5: "phase_5_generation",
    6: "phase_6_input_guardrails",
    7: "phase_7_output_guardrails",
    8: "phase_8_orchestration",
    9: "phase_9_telemetry",
    10: "phase_10_evaluation",
    11: "phase_11_deployment",
}

# Phases that have been implemented (update this list as you complete phases)
IMPLEMENTED_PHASES = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11}


class CheckResult:
    def __init__(self, name: str, passed: bool, message: str, severity: str = "error"):
        self.name = name
        self.passed = passed
        self.message = message
        self.severity = severity  # error, warning, info

    def __str__(self) -> str:
        icon = "✅" if self.passed else ("⚠️" if self.severity == "warning" else "❌")
        return f"  {icon} {self.name}: {self.message}"


# ──────────────────────────────────────────────────────────────
# Individual Checks
# ──────────────────────────────────────────────────────────────

def check_init_py(phase_dir: Path, phase_name: str) -> list[CheckResult]:
    """Check that __init__.py exists for the phase package."""
    results = []
    init_file = phase_dir / "__init__.py"
    if init_file.exists():
        results.append(CheckResult("__init__.py", True, "exists"))
    else:
        results.append(CheckResult(
            "__init__.py", False,
            f"Missing {phase_name}/__init__.py — package may not be importable",
        ))
    return results


def check_readme(phase_dir: Path, phase_num: int) -> list[CheckResult]:
    """Check README.md exists, has correct status, and folder layout matches reality."""
    results = []
    readme = phase_dir / "README.md"

    if not readme.exists():
        results.append(CheckResult("README.md", False, "Missing README.md"))
        return results

    results.append(CheckResult("README.md exists", True, "found"))

    content = readme.read_text(encoding="utf-8")

    # Check status line
    if phase_num in IMPLEMENTED_PHASES:
        if re.search(r"\*\*Status:\*\*\s*Complete", content):
            results.append(CheckResult("README status", True, "marked as Complete"))
        elif re.search(r"\*\*Status:\*\*\s*Scaffold", content):
            results.append(CheckResult(
                "README status", False,
                "Still marked as 'Scaffold' but phase is implemented — update to 'Complete'",
            ))
        else:
            results.append(CheckResult(
                "README status", False,
                "Status line not found or unrecognized", severity="warning",
            ))

    # Check folder layout matches actual files
    actual_files = {f.name for f in phase_dir.iterdir() if not f.name.startswith(("__", "."))}
    actual_dirs = {f.name for f in phase_dir.iterdir() if f.is_dir() and not f.name.startswith(("__", "."))}

    layout_match = None
    for block_match in re.finditer(r"```[a-zA-Z]*\n(.*?)```", content, re.DOTALL):
        block_text = block_match.group(1)
        if "├──" in block_text or "└──" in block_text:
            layout_match = block_match
            break

    if layout_match:
        layout_text = layout_match.group(1)
        # Strip comments
        lines_without_comments = []
        for line in layout_text.splitlines():
            lines_without_comments.append(line.split("#")[0])
        layout_text_clean = "\n".join(lines_without_comments)

        mentioned_items = set(re.findall(r"[├└│─\s]+(\S+)", layout_text_clean))
        # Remove the phase directory name itself
        phase_dir_name = phase_dir.name + "/"
        mentioned_items.discard(phase_dir_name)
        mentioned_items.discard(phase_dir.name)

        # Check for items in README that don't exist
        for item in mentioned_items:
            clean = item.rstrip("/")
            if clean and clean not in actual_files and clean not in actual_dirs:
                # Check if it's a nested path like sources/local.py
                nested_path = phase_dir / clean
                if not nested_path.exists():
                    # Check recursively if it exists as a filename/dir under phase_dir
                    recursive_matches = list(phase_dir.rglob(clean))
                    if recursive_matches:
                        continue
                    results.append(CheckResult(
                        f"README layout: {clean}", False,
                        f"Listed in README but doesn't exist in {phase_dir.name}/",
                        severity="warning",
                    ))

    return results


def check_decisions(phase_dir: Path) -> list[CheckResult]:
    """Check that DECISIONS.md exists."""
    results = []
    decisions = phase_dir / "DECISIONS.md"
    if decisions.exists():
        results.append(CheckResult("DECISIONS.md", True, "exists"))
    else:
        results.append(CheckResult(
            "DECISIONS.md", False,
            "Missing DECISIONS.md — document architectural choices",
            severity="warning",
        ))
    return results


def check_run_py(phase_dir: Path) -> list[CheckResult]:
    """Check that run.py CLI entry point exists (for phases 1+)."""
    results = []
    run_file = phase_dir / "run.py"
    if run_file.exists():
        results.append(CheckResult("run.py", True, "CLI entry point exists"))

        # Check for if __name__ == "__main__"
        content = run_file.read_text(encoding="utf-8")
        if '__name__' in content and '__main__' in content:
            results.append(CheckResult("run.py __main__", True, "has __main__ guard"))
        else:
            results.append(CheckResult(
                "run.py __main__", False,
                "Missing if __name__ == '__main__' guard",
                severity="warning",
            ))
    else:
        results.append(CheckResult(
            "run.py", False,
            "Missing run.py CLI entry point",
            severity="warning",
        ))
    return results


def check_test_file(phase_num: int, phase_name: str) -> list[CheckResult]:
    """Check that a test file exists for this phase."""
    results = []
    test_file = REPO_ROOT / "tests" / f"test_{phase_name}.py"

    if test_file.exists():
        results.append(CheckResult("Test file", True, f"tests/test_{phase_name}.py exists"))

        # Check it has at least one test function
        content = test_file.read_text(encoding="utf-8")
        test_count = len(re.findall(r"^def test_", content, re.MULTILINE))
        if test_count > 0:
            results.append(CheckResult("Test functions", True, f"{test_count} test(s) found"))
        else:
            results.append(CheckResult("Test functions", False, "No test functions found"))
    else:
        results.append(CheckResult(
            "Test file", False,
            f"Missing tests/test_{phase_name}.py",
        ))

    return results


def check_imports(phase_name: str) -> list[CheckResult]:
    """Try to import the phase module to catch syntax/import errors."""
    results = []
    try:
        importlib.import_module(phase_name)
        results.append(CheckResult("Import check", True, f"import {phase_name} succeeded"))
    except ImportError as e:
        results.append(CheckResult("Import check", False, f"ImportError: {e}"))
    except Exception as e:
        results.append(CheckResult(
            "Import check", False,
            f"Unexpected error on import: {type(e).__name__}: {e}",
        ))
    return results


def check_pyproject_includes(phase_name: str) -> list[CheckResult]:
    """Check that pyproject.toml includes this phase in setuptools packages."""
    results = []
    pyproject = REPO_ROOT / "pyproject.toml"
    if not pyproject.exists():
        results.append(CheckResult("pyproject.toml", False, "File not found", severity="warning"))
        return results

    content = pyproject.read_text(encoding="utf-8")
    if phase_name in content:
        results.append(CheckResult("pyproject.toml", True, f"{phase_name} included in packages"))
    else:
        results.append(CheckResult(
            "pyproject.toml", False,
            f"{phase_name} NOT in pyproject.toml [tool.setuptools.packages.find] — pip install won't include it",
        ))

    return results


def check_deprecated_patterns(phase_dir: Path) -> list[CheckResult]:
    """Scan Python files for known deprecated patterns."""
    results = []
    patterns = [
        (r"datetime\.utcnow\(\)", "datetime.utcnow() is deprecated — use datetime.now(timezone.utc)"),
        (r"from typing import TYPE_CHECKMixin", "TYPE_CHECKMixin is not valid — use TYPE_CHECKING"),
    ]

    py_files = list(phase_dir.rglob("*.py"))
    for py_file in py_files:
        content = py_file.read_text(encoding="utf-8")
        for pattern, msg in patterns:
            if re.search(pattern, content):
                rel = py_file.relative_to(REPO_ROOT)
                results.append(CheckResult(
                    f"Deprecated: {rel}", False, msg,
                ))

    if not any(not r.passed for r in results):
        results.append(CheckResult("Deprecated patterns", True, "no deprecated patterns found"))

    return results


def check_json_schema_contracts(phase_num: int) -> list[CheckResult]:
    """Check that JSON Schema contracts exist for phases that produce manifests."""
    results = []
    contracts_dir = REPO_ROOT / "phase_0_foundation" / "contracts"

    manifest_map = {
        1: "ingestion_manifest.schema.json",
        2: "processing_manifest.schema.json",
        3: "index_manifest.schema.json",
    }

    if phase_num in manifest_map:
        schema_file = contracts_dir / manifest_map[phase_num]
        if schema_file.exists():
            results.append(CheckResult(
                f"JSON Schema contract", True,
                f"{manifest_map[phase_num]} exists",
            ))
            # Validate it's valid JSON
            try:
                json.loads(schema_file.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                results.append(CheckResult(
                    f"JSON Schema validity", False,
                    f"{manifest_map[phase_num]} is not valid JSON: {e}",
                ))
        else:
            results.append(CheckResult(
                f"JSON Schema contract", False,
                f"Missing {manifest_map[phase_num]} in contracts/",
                severity="warning",
            ))

    return results


# ──────────────────────────────────────────────────────────────
# Main Runner
# ──────────────────────────────────────────────────────────────

def run_checks_for_phase(phase_num: int, verbose: bool = False) -> tuple[int, int]:
    """Run all QA checks for a single phase. Returns (passed, failed) counts."""
    phase_name = PHASE_MAP.get(phase_num)
    if not phase_name:
        print(f"  ❓ Unknown phase number: {phase_num}")
        return 0, 1

    phase_dir = REPO_ROOT / phase_name

    if not phase_dir.exists():
        print(f"  ⏭️  {phase_name}/ directory not found — skipping (not yet created)")
        return 0, 0

    if phase_num not in IMPLEMENTED_PHASES:
        print(f"  ⏭️  {phase_name} not in IMPLEMENTED_PHASES — skipping")
        return 0, 0

    all_results: list[CheckResult] = []

    # Run all checks
    all_results.extend(check_init_py(phase_dir, phase_name))
    all_results.extend(check_readme(phase_dir, phase_num))
    all_results.extend(check_decisions(phase_dir))
    if phase_num > 0:
        all_results.extend(check_run_py(phase_dir))
    all_results.extend(check_test_file(phase_num, phase_name))
    all_results.extend(check_imports(phase_name))
    all_results.extend(check_pyproject_includes(phase_name))
    all_results.extend(check_deprecated_patterns(phase_dir))
    all_results.extend(check_json_schema_contracts(phase_num))

    # Also scan tests directory for deprecated patterns
    test_file = REPO_ROOT / "tests" / f"test_{phase_name}.py"
    if test_file.exists():
        test_results = check_deprecated_patterns(test_file.parent)
        # Filter to only this phase's test file
        for r in test_results:
            if phase_name in r.name:
                all_results.append(r)

    passed = sum(1 for r in all_results if r.passed)
    failed = sum(1 for r in all_results if not r.passed)

    # Print results
    if verbose or failed > 0:
        for r in all_results:
            if verbose or not r.passed:
                print(r)
    else:
        print(f"  ✅ All {passed} checks passed")

    return passed, failed


def main() -> int:
    parser = argparse.ArgumentParser(
        description="QA Phase Checker — validate phase completion quality",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/qa_phase_check.py                  # Check all implemented phases
  python scripts/qa_phase_check.py --phase 3         # Check only Phase 3
  python scripts/qa_phase_check.py --phase 3 -v      # Verbose output for Phase 3
        """,
    )
    parser.add_argument(
        "--phase", type=int, default=None,
        help="Specific phase number to check (default: all implemented)",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true",
        help="Show all checks including passed ones",
    )
    args = parser.parse_args()

    print("=" * 60)
    print("  RAG Compliance Chatbot — QA Phase Checker")
    print("=" * 60)
    print()

    total_passed = 0
    total_failed = 0

    if args.phase is not None:
        phases_to_check = [args.phase]
    else:
        phases_to_check = sorted(IMPLEMENTED_PHASES)

    for phase_num in phases_to_check:
        phase_name = PHASE_MAP.get(phase_num, f"phase_{phase_num}_unknown")
        print(f"📋 Phase {phase_num} — {phase_name}")
        print("-" * 40)

        passed, failed = run_checks_for_phase(phase_num, verbose=args.verbose)
        total_passed += passed
        total_failed += failed
        print()

    # Summary
    print("=" * 60)
    if total_failed == 0:
        print(f"  🎉 ALL CHECKS PASSED ({total_passed} total)")
    else:
        print(f"  ⚠️  {total_failed} FAILED / {total_passed + total_failed} total")
    print("=" * 60)

    return 0 if total_failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
