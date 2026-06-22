"""
Phase 0 bootstrap — verify config, tenant profiles, and optional LLM connectivity.

Usage:
    python -m phase_0_foundation.bootstrap
    python -m phase_0_foundation.bootstrap --check-llm
"""

from __future__ import annotations

import argparse
import sys

from phase_0_foundation.config.settings import get_settings
from phase_0_foundation.config.tenant_loader import load_tenant
from phase_0_foundation.providers.base import LLMMessage
from phase_0_foundation.providers.factory import get_llm_provider
from phase_0_foundation.shared.logging import configure_logging, get_logger


def run_bootstrap(*, check_llm: bool = False) -> int:
    settings = get_settings()
    configure_logging(settings)
    log = get_logger("phase_0.bootstrap")

    log.info(
        "phase_0_bootstrap_start",
        app_env=settings.app_env,
        llm_provider=settings.llm_provider.value,
        embedding_provider=settings.embedding_provider.value,
        default_tenant=settings.default_tenant_id,
    )

    tenant = load_tenant(settings.default_tenant_id)
    log.info(
        "tenant_loaded",
        tenant_id=tenant.tenant_id,
        display_name=tenant.display_name,
        jurisdictions=tenant.jurisdictions,
        domains=[d.value for d in tenant.compliance_domains],
    )

    if check_llm:
        provider = get_llm_provider(settings)
        response = provider.generate(
            [
                LLMMessage(role="system", content="You are a concise assistant."),
                LLMMessage(role="user", content="Reply with exactly: PHASE_0_OK"),
            ],
            max_output_tokens=32,
        )
        log.info(
            "llm_smoke_test",
            provider=response.provider,
            model=response.model,
            reply_preview=response.content[:80],
            token_usage=response.token_usage,
        )
        if "PHASE_0_OK" not in response.content.upper():
            log.warning("llm_smoke_test_unexpected_reply", reply=response.content)

    log.info(
        "phase_0_bootstrap_complete",
        data_dirs=str(settings.data_dir),
        chroma_dir=str(settings.chroma_persist_dir),
    )
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 0 foundation bootstrap")
    parser.add_argument(
        "--check-llm",
        action="store_true",
        help="Call configured LLM provider (requires API key in .env)",
    )
    args = parser.parse_args()

    try:
        code = run_bootstrap(check_llm=args.check_llm)
        raise SystemExit(code)
    except KeyboardInterrupt:
        raise
    except SystemExit:
        raise
    except Exception as exc:
        configure_logging(get_settings())
        get_logger("phase_0.bootstrap").error("bootstrap_failed", error=str(exc))
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
