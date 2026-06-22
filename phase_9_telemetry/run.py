"""CLI entry point for simulating and exporting Prometheus metrics from Phase 9 Telemetry."""

from __future__ import annotations

import argparse
import sys
import time
from uuid import uuid4

from phase_0_foundation.config.settings import get_settings
from phase_0_foundation.shared.logging import configure_logging
from phase_9_telemetry.telemetry import TelemetryFacade


def main() -> int:
    settings = get_settings()
    configure_logging(settings)

    parser = argparse.ArgumentParser(
        description="Simulate and print metrics using Phase 9 Telemetry registry."
    )
    parser.add_argument(
        "--simulate",
        action="store_true",
        help="Simulate standard pipeline telemetry events",
    )
    parser.add_argument(
        "--tenant",
        type=str,
        default="demo_supply_co",
        help="Tenant ID to register metrics under",
    )
    args = parser.parse_args()

    # Create run and correlation ids
    run_id = str(uuid4())
    correlation_id = str(uuid4())

    print("\n=== Phase 9 Telemetry CLI ===")
    
    # 1. Tracing Span Example
    print("\nExecuting traced operation:")
    with TelemetryFacade.start_span("cli_demo_operation", trace_id=correlation_id, span_id=run_id):
        # Perform minor workload
        time.sleep(0.05)
        print("  -> Logged span completion to structlog")

    # 2. Simulate metrics
    if args.simulate:
        print(f"\nSimulating metrics for tenant: {args.tenant}...")
        
        # Counter simulations
        TelemetryFacade.record_counter(
            "rag_requests_total",
            value=1.0,
            labels={"tenant": args.tenant, "status": "success"}
        )
        TelemetryFacade.record_counter(
            "rag_tokens_total",
            value=150.0,
            labels={"tenant": args.tenant, "type": "input"}
        )
        TelemetryFacade.record_counter(
            "rag_tokens_total",
            value=250.0,
            labels={"tenant": args.tenant, "type": "output"}
        )
        
        # Histogram simulations
        TelemetryFacade.record_histogram(
            "rag_request_duration_seconds",
            value=0.450,
            labels={"tenant": args.tenant}
        )
        TelemetryFacade.record_histogram(
            "rag_request_duration_seconds",
            value=0.520,
            labels={"tenant": args.tenant}
        )
        
        # Log event simulation
        TelemetryFacade.log_event(
            phase="phase_9_telemetry",
            event="cli_simulation_run",
            run_id=run_id,
            correlation_id=correlation_id,
            tenant_id=args.tenant,
            duration_ms=50.0,
            metadata={"simulated": True}
        )

    # 3. Print Exposition Format
    print("\nExposing Prometheus metrics registry:")
    print("-" * 50)
    print(TelemetryFacade.get_prometheus_metrics())
    print("-" * 50)

    return 0


if __name__ == "__main__":
    sys.exit(main())
