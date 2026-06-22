"""Streamlit UI Frontend for the RAG Compliance Chatbot."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Any

import httpx
import streamlit as st

# Ensure PYTHONPATH includes repo root for local imports
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Setup page config
st.set_page_config(
    page_title="RAG Compliance Hub",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom premium styling
st.markdown(
    """
    <style>
    /* Main Layout */
    .stApp {
        background-color: #0f172a;
        color: #e2e8f0;
        font-family: 'Outfit', 'Inter', sans-serif;
    }
    
    /* Header styling */
    .main-title {
        font-size: 2.2rem;
        font-weight: 800;
        background: linear-gradient(135deg, #38bdf8, #0369a1);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .main-subtitle {
        font-size: 1rem;
        color: #94a3b8;
        margin-bottom: 2rem;
    }
    
    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: #1e293b !important;
        border-right: 1px solid #334155;
    }
    
    /* Card design for citations */
    .citation-card {
        background-color: #1e293b;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 12px;
        margin: 8px 0;
        transition: transform 0.2s, border-color 0.2s;
    }
    .citation-card:hover {
        transform: translateY(-2px);
        border-color: #38bdf8;
        cursor: pointer;
    }
    .citation-header {
        font-weight: 700;
        color: #38bdf8;
        font-size: 0.9rem;
        margin-bottom: 4px;
    }
    .citation-excerpt {
        font-size: 0.85rem;
        color: #cbd5e1;
        font-style: italic;
    }
    
    /* Telemetry trace bar */
    .trace-container {
        background-color: #1e293b;
        border-left: 4px solid #38bdf8;
        padding: 10px 16px;
        margin: 10px 0;
        border-radius: 0 8px 8px 0;
    }
    .trace-bar {
        height: 6px;
        background-color: #38bdf8;
        border-radius: 3px;
        margin-top: 4px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ──────────────────────────────────────────────────────────────
# Connectivity Helpers
# ──────────────────────────────────────────────────────────────

@st.cache_resource
def get_local_pipeline() -> Any:
    """Instantiate and cache the local pipeline in Dev Mode."""
    try:
        # Pre-set mock key if no key is present in environment/file
        if not os.environ.get("GEMINI_API_KEY"):
            # Try to read .env
            env_path = REPO_ROOT / ".env"
            has_key = False
            if env_path.exists():
                for line in env_path.read_text(encoding="utf-8").splitlines():
                    if line.strip().startswith("GEMINI_API_KEY="):
                        val = line.split("=", 1)[1].strip().strip('"').strip("'")
                        if val:
                            has_key = True
                            break
            if not has_key:
                os.environ["GEMINI_API_KEY"] = "mock_key"

        from phase_0_foundation.config.settings import get_settings
        from phase_8_orchestration.pipeline.chat_pipeline import ChatPipeline

        settings = get_settings()
        return ChatPipeline(settings)
    except Exception as e:
        st.sidebar.error(f"Failed to load local pipeline: {e}")
        return None


def call_backend(
    query: str,
    tenant_id: str,
    domains: list[str],
    jurisdiction: str | None,
    backend_url: str | None,
) -> dict[str, Any] | None:
    """Executes a chat pipeline request (hybrid routing)."""
    # 1. Prepare Request Data
    payload = {
        "query": query,
        "tenant_id": tenant_id,
        "compliance_domains": domains,
    }
    if jurisdiction and jurisdiction != "None/All":
        payload["jurisdiction"] = jurisdiction

    # 2. Remote API Mode
    if backend_url:
        try:
            cleaned_url = backend_url.rstrip("/")
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(f"{cleaned_url}/v1/chat", json=payload)
                if resp.status_code == 200:
                    return resp.json()
                else:
                    st.error(f"API returned error status: {resp.status_code}\n{resp.text}")
                    return None
        except Exception as e:
            st.error(f"Failed to connect to API server at {backend_url}: {e}")
            return None

    # 3. Local Dev Mode
    pipeline = get_local_pipeline()
    if not pipeline:
        st.error("No active backend configured (Failed to load local orchestrator).")
        return None

    try:
        from phase_0_foundation.schemas.models import ChatRequest, ComplianceDomain
        req = ChatRequest(
            query=query,
            tenant_id=tenant_id,
            compliance_domains=[ComplianceDomain(d.lower()) for d in domains],
            jurisdiction=None if jurisdiction == "None/All" else jurisdiction,
        )
        response = pipeline.run(req)
        return response.model_dump()
    except Exception as e:
        st.error(f"Local pipeline execution failed: {e}")
        return None


def fetch_remote_metrics(backend_url: str) -> str:
    """Fetches Prometheus exposition text from the remote endpoint."""
    try:
        cleaned_url = backend_url.rstrip("/")
        resp = httpx.get(f"{cleaned_url}/v1/metrics", timeout=5.0)
        if resp.status_code == 200:
            return resp.text
        return f"Error: Received status {resp.status_code}"
    except Exception as e:
        return f"Error: Connect failed: {e}"


# ──────────────────────────────────────────────────────────────
# Sidebar Panel Configuration
# ──────────────────────────────────────────────────────────────

st.sidebar.markdown("### 🛡️ System Control Panel")

# 1. Connectivity Settings
conn_mode = st.sidebar.radio(
    "Execution Mode",
    ["Local Hybrid (Direct Python Import)", "Remote API Server"],
    help="Local Hybrid executes the orchestrator in-process. Remote API queries a hosted web service.",
)

backend_api_url = None
if conn_mode == "Remote API Server":
    backend_api_url = st.sidebar.text_input(
        "API Server Base URL",
        value=os.environ.get("BACKEND_API_URL", "http://127.0.0.1:8000"),
        placeholder="https://your-api.railway.app",
    )

st.sidebar.markdown("---")

# 2. RAG Scope Settings
st.sidebar.markdown("### ⚙️ RAG Query Configuration")

selected_tenant = st.sidebar.selectbox(
    "Active Tenant Context",
    ["demo_supply_co", "global_corp", "sme_logistics"],
    index=0,
)

selected_jurisdiction = st.sidebar.selectbox(
    "Target Jurisdiction Filter",
    ["None/All", "EU", "US", "UK", "Global"],
    index=0,
)

selected_domains = st.sidebar.multiselect(
    "Enforce Compliance Domains",
    ["ESG", "Sanctions", "Privacy", "General"],
    default=["ESG", "Sanctions", "Privacy"],
)

st.sidebar.markdown("---")


# ──────────────────────────────────────────────────────────────
# Main Application Interface
# ──────────────────────────────────────────────────────────────

st.markdown("<div class='main-title'>🛡️ Compliance Guard RAG Hub</div>", unsafe_allow_html=True)
st.markdown(
    "<div class='main-subtitle'>Minimalist interface for exploring supply chain regulatory requirements, tracing LLM citation accuracy, and auditing real-time guardrail decisions.</div>",
    unsafe_allow_html=True,
)

# Chat session state initialization
if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_response" not in st.session_state:
    st.session_state.last_response = None

# Render Chat History
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# User Input
if user_query := st.chat_input("Enter your compliance query (e.g. 'What are the rules for EU ESG supply disclosures?')..."):
    # Render user message
    st.session_state.messages.append({"role": "user", "content": user_query})
    with st.chat_message("user"):
        st.write(user_query)

    # Call Pipeline API
    with st.chat_message("assistant"):
        with st.spinner("Processing through input guardrails, retrieving contexts, and generating compliance verification..."):
            response_payload = call_backend(
                query=user_query,
                tenant_id=selected_tenant,
                domains=selected_domains,
                jurisdiction=selected_jurisdiction,
                backend_url=backend_api_url,
            )

        if response_payload:
            answer = response_payload.get("answer", "No response returned.")
            blocked = response_payload.get("blocked", False)
            st.session_state.last_response = response_payload

            # Append assistant message
            st.session_state.messages.append({"role": "assistant", "content": answer})
            st.write(answer)
        else:
            st.error("Failed to generate response. Check connectivity configurations.")

# ──────────────────────────────────────────────────────────────
# Interactive Auditor Inspector (Right Column / Bottom Layout)
# ──────────────────────────────────────────────────────────────

if st.session_state.last_response:
    st.markdown("---")
    st.markdown("### 📋 Real-Time Auditor Trace Inspector")
    
    resp = st.session_state.last_response
    run_id = resp.get("run_id", "N/A")
    corr_id = resp.get("correlation_id", "N/A")
    blocked = resp.get("blocked", False)
    flags = [f.get("value") if isinstance(f, dict) else str(f) for f in resp.get("guardrail_flags", [])]
    citations = resp.get("citations", [])

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Run ID Reference", run_id[:13] + "...")
        st.caption(f"Full ID: `{run_id}`")
    with col2:
        st.metric("Correlation ID", corr_id[:13] + "...")
        st.caption(f"Full ID: `{corr_id}`")
    with col3:
        status_label = "🔴 BLOCKED" if blocked else "🟢 ALLOWED"
        st.metric("Pipeline Status", status_label)
        st.caption(f"Triggered Flags: `{flags}`")

    # Render Citations Browser
    if citations:
        st.markdown("#### 📖 Context Citations & Grounding")
        cols = st.columns(min(len(citations), 3))
        for idx, cit in enumerate(citations):
            col_idx = idx % len(cols)
            with cols[col_idx]:
                source = cit.get("source", "compliance_doc")
                chunk_id = cit.get("chunk_id", "unknown_chunk")
                excerpt = cit.get("excerpt", "No text excerpt available.")
                page = cit.get("page_number", "N/A")
                
                st.markdown(
                    f"""
                    <div class='citation-card'>
                        <div class='citation-header'>📎 Source: {source} (Page {page})</div>
                        <div class='citation-excerpt'>"{excerpt[:160]}..."</div>
                        <div style='font-size: 0.75rem; color: #64748b; margin-top: 4px;'>ID: {chunk_id}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # Render Telemetry Trace Logs
    st.markdown("#### ⚡ Pipeline Execution Telemetry")
    
    # Try to load trace log JSON
    trace_data = None
    if backend_api_url:
        try:
            with httpx.Client() as client:
                t_resp = client.get(f"{backend_api_url.rstrip()}/v1/trace/{run_id}", timeout=2.0)
                if t_resp.status_code == 200:
                    trace_data = t_resp.json()
        except Exception:
            pass
    else:
        # Load local trace file
        audit_file = REPO_ROOT / "data" / "manifests" / "audit" / f"{run_id}.json"
        if audit_file.exists():
            try:
                import json
                trace_data = json.loads(audit_file.read_text(encoding="utf-8"))
            except Exception:
                pass

    if trace_data and "events" in trace_data:
        for event in trace_data["events"]:
            phase = event.get("phase", "unknown")
            event_name = event.get("event", "event")
            duration = event.get("duration_ms")
            
            dur_str = f"{duration:.2f} ms" if duration is not None else "N/A"
            
            st.markdown(
                f"""
                <div class='trace-container'>
                    <div style='display: flex; justify-content: space-between; font-size: 0.85rem;'>
                        <strong>{phase}</strong> ({event_name})
                        <span style='color: #38bdf8;'>{dur_str}</span>
                    </div>
                    <div class='trace-bar'></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.info("Performance telemetry logs not available for this run. Launch the FastAPI server to access full audit traces.")

# ──────────────────────────────────────────────────────────────
# Prometheus Scrape Explorer (Bottom Panel)
# ──────────────────────────────────────────────────────────────

st.sidebar.markdown("### 📊 Metrics Exposition Explorer")
if st.sidebar.button("Expose Live Prometheus Metrics"):
    st.markdown("---")
    st.markdown("### 📊 Live Prometheus Scrape Registry (`/metrics`)")
    
    if backend_api_url:
        metrics_payload = fetch_remote_metrics(backend_api_url)
    else:
        # Fetch from local registry
        try:
            from phase_9_telemetry.telemetry import TelemetryFacade
            metrics_payload = TelemetryFacade.get_prometheus_metrics()
        except Exception as e:
            metrics_payload = f"Error fetching local metrics: {e}"
            
    st.code(metrics_payload, language="text")
