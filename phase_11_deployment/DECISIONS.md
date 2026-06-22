# Architectural Decisions — Phase 11 (Streamlit UI & Deployment)

This document details the design and deployment choices made for the RAG compliance chatbot Streamlit interface.

---

## 1. Hybrid Client Architecture (Local vs. Remote)

### Context
Streamlit Community Cloud is a stateless environment that runs the client UI. However, the vector store (Chroma DB) and the audit logs are currently file-based and run locally. To bridge this:
- We could run the entire backend and frontend in a single Streamlit process. This works locally, but fails on Streamlit Community Cloud where the database and source docs don't exist.
- We could require a running API server. This works in production, but makes local development/testing more complex by requiring the user to run FastAPI concurrently.

### Decision
We implemented a **hybrid routing model** in [app.py](file:///c:/RAG%20COMPLIANCE%20CHATBOT/RAG-COMPLIANCE-CHATBOT/phase_11_deployment/app.py):
- **Local Mode**: If `BACKEND_API_URL` is not set, the app directly imports the backend Python modules (`ChatPipeline`, `get_settings`) and executes the pipeline in-process. This enables immediate out-of-the-box local runs.
- **Remote Mode**: If `BACKEND_API_URL` is set, the app connects to the hosted FastAPI endpoints over HTTP (`httpx`) to run guardrails, retrieve context, log events, and retrieve traceback traces.

---

## 2. UI Design & Premium Aesthetics

### Context
Streamlit's default UI styling is functional but basic. A regulatory/compliance application needs to feel premium, secure, and modern.

### Decision
We injected a customized vanilla CSS styling sheet into the page context:
- **Color Palette**: Dark Slate background (`#0f172a`), Dark Blue/Gray cards (`#1e293b`), and bright sky blue/teal highlight accents (`#38bdf8`) for a modern, dashboard-centric appearance.
- **Typography**: Clean, sans-serif design prioritizing readability of complex regulatory texts.
- **Micro-Animations & Cards**: Clickable citation cards scale/hover with subtle transitions to feel responsive.
- **Interactive Auditor Trace**: Timing durations for each stage (Input Guardrails -> Retrieval -> Generation -> Output Guardrails) are rendered using customized progress bars to visually showcase processing latency.

---

## 3. Secret Management in Option 4

### Context
When deployed to Streamlit Community Cloud (Option 4), the API key for Gemini and the URL for the FastAPI backend must be stored securely.

### Decision
- The Streamlit app reads `BACKEND_API_URL` and `GEMINI_API_KEY` from the system environment.
- On Streamlit Community Cloud, these are securely stored in the **App Secrets panel** (Streamlit injects them as standard environment variables at runtime).
- Locally, the app falls back to loading variables from the `.env` file via `pydantic-settings`.
