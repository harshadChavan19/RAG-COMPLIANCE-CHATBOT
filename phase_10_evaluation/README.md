# Phase 10 — Evaluation

**Status:** Complete  
**Depends on:** Phases 1–9  
**Feeds into:** CI/CD quality gates

## Purpose

Measure RAG quality, guardrail effectiveness, and compliance coverage for supply chain domains.

## Folder Layout

```
phase_10_evaluation/
├── __init__.py
├── datasets/
│   ├── golden_qa.json
│   └── adversarial.json
├── metrics/
│   └── evaluators.py
├── runners/
│   ├── rag_eval.py
│   └── guardrail_eval.py
├── DECISIONS.md
└── README.md
```

## Eval Dimensions

| Dimension | Metric |
|-----------|--------|
| Faithfulness | Answer grounded in retrieved context |
| Citation accuracy | Correct chunk_id → source mapping |
| Guardrail recall | Blocks known bad inputs/outputs |
| Latency | Execution duration |

## Usage

Run evaluation runners from the project root:
```bash
python -m phase_10_evaluation.runners.rag_eval
python -m phase_10_evaluation.runners.guardrail_eval
```
Report results are written to `phase_10_evaluation/reports/`.
