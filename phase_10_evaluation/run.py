"""CLI entry point for running all Phase 10 evaluations (RAG quality and guardrails recall)."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def run_runner(module_name: str, args: list[str]) -> int:
    """Run a runner module as a subprocess to avoid polluting sys.argv and state."""
    cmd = [sys.executable, "-m", module_name] + args
    print(f"Running command: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    return result.returncode


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Unified Phase 10 Evaluation Suite Runner."
    )
    parser.add_argument(
        "--mode",
        choices=["all", "rag", "guardrail"],
        default="all",
        help="Which evaluations to run (default: all)",
    )
    parser.add_argument(
        "--rag-dataset",
        type=str,
        default="phase_10_evaluation/datasets/golden_qa.json",
        help="Path to the golden Q&A dataset",
    )
    parser.add_argument(
        "--guard-dataset",
        type=str,
        default="phase_10_evaluation/datasets/adversarial.json",
        help="Path to the adversarial payloads dataset",
    )
    args = parser.parse_args()

    exit_code = 0

    if args.mode in ("all", "rag"):
        print("\n=== Launching RAG Quality Evaluation ===")
        code = run_runner(
            "phase_10_evaluation.runners.rag_eval",
            ["--dataset", args.rag_dataset],
        )
        if code != 0:
            exit_code = 1

    if args.mode in ("all", "guardrail"):
        print("\n=== Launching Guardrails Recall Evaluation ===")
        code = run_runner(
            "phase_10_evaluation.runners.guardrail_eval",
            ["--dataset", args.guard_dataset],
        )
        if code != 0:
            exit_code = 1

    if exit_code == 0:
        print("\n🎉 Evaluation suite completed successfully!")
    else:
        print("\n⚠️ Evaluation suite completed with failures.")

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
