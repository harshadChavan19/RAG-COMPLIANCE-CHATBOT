# Phase 11 — Streamlit UI & Local App

**Status:** Complete  
**Depends on:** All phases

## Purpose

Provide a premium, interactive Streamlit interface for the RAG compliance chatbot, allowing users to query supply chain compliance documents, view source citations, and inspect real-time guardrail and latency telemetry logs.

## Folder Layout

```
phase_11_deployment/
├── app.py             # Streamlit main application entry point
├── DECISIONS.md       # Architectural decisions document
└── README.md          # This documentation file
```

## Running the App

Launch the Streamlit app locally using:

```powershell
.venv\Scripts\streamlit run phase_11_deployment/app.py
```

### Options:
- **Local Dev Mode**: Runs the complete orchestration pipeline in-process. Requires a local Chroma DB and `.env` setup.
- **Remote API Mode**: In the sidebar control panel, select "Remote API Server" and enter your FastAPI backend URL (e.g. `http://127.0.0.1:8000` or a deployed host on Railway/Render).

## Features

- **Query Interface**: Modern search input for compliance questions with real-time response generation.
- **Citations & Grounding**: Interactive cards displaying matching source document sections, page numbers, and exact excerpts.
- **Auditor Trace Panel**: Sidebar and bottom inspector metrics displaying `run_id`, `correlation_id`, and step-by-step processing timing bar visualizers.
- **Exposition Explorer**: Inspect live Prometheus exposition metrics (`/metrics`) directly from the UI.
