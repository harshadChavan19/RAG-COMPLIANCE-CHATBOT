"""CLI entry point for running the compliance generation pipeline."""

from __future__ import annotations

import argparse
import sys

from phase_0_foundation.config.settings import get_settings
from phase_0_foundation.config.tenant_loader import load_tenant
from phase_0_foundation.schemas.models import ComplianceDomain
from phase_0_foundation.shared.logging import configure_logging, get_logger
from phase_3_indexing.chroma_store import ChromaStore
from phase_3_indexing.embedders import get_embedder
from phase_4_retrieval.retriever import ComplianceRetriever
from phase_5_generation.generator import ComplianceGenerator


def main() -> int:
    settings = get_settings()
    configure_logging(settings)
    logger = get_logger(__name__)

    parser = argparse.ArgumentParser(
        description="Query retriever and generate grounded compliance answers."
    )
    parser.add_argument(
        "--tenant",
        type=str,
        default=settings.default_tenant_id,
        help=f"Tenant ID to retrieve from (default: {settings.default_tenant_id})",
    )
    parser.add_argument(
        "--query",
        type=str,
        required=True,
        help="The query to answer",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=None,
        help="Number of chunks to retrieve",
    )
    parser.add_argument(
        "--jurisdiction",
        type=str,
        default=None,
        help="Filter by jurisdiction",
    )
    parser.add_argument(
        "--domains",
        type=str,
        default=None,
        help="Comma-separated compliance domains to filter by (e.g. privacy,esg)",
    )
    args = parser.parse_args()

    try:
        tenant_config = load_tenant(args.tenant)
    except Exception as e:
        logger.error("Failed to load tenant configuration", tenant_id=args.tenant, error=str(e))
        return 1

    if not tenant_config.enabled:
        logger.warning("Tenant is disabled, skipping generation", tenant_id=tenant_config.tenant_id)
        return 0

    # Parse domains if provided
    compliance_domains = None
    if args.domains:
        try:
            compliance_domains = [
                ComplianceDomain(d.strip()) for d in args.domains.split(",") if d.strip()
            ]
        except ValueError as e:
            logger.error("Invalid compliance domain provided", error=str(e))
            return 1

    try:
        # Initialize dependencies
        chroma_store = ChromaStore(settings)
        embedder = get_embedder(settings)
        retriever = ComplianceRetriever(settings, chroma_store, embedder)
        generator = ComplianceGenerator(settings)

        logger.info(
            "Running generation CLI",
            tenant_id=tenant_config.tenant_id,
            query=args.query,
            jurisdiction=args.jurisdiction,
            domains=args.domains,
        )

        # 1. Retrieve
        retrieval_result = retriever.retrieve(
            query=args.query,
            tenant_id=tenant_config.tenant_id,
            top_k=args.top_k,
            jurisdiction=args.jurisdiction,
            compliance_domains=compliance_domains,
        )

        # 2. Generate
        result = generator.generate(
            query=args.query,
            chunks=retrieval_result.chunks,
        )

        print("\n=== Generation Results ===")
        print(f"Run ID: {result.run_id}")
        print(f"Model: {result.model} | Provider: {result.provider}")
        print(f"Token Usage: {result.token_usage}")
        print("-" * 50)
        print("Generated Answer:")
        print(result.draft_answer)
        print("-" * 50)
        print("Citations:")
        for idx, citation in enumerate(result.citations, 1):
            print(f"[{idx}] Chunk ID: {citation.chunk_id}")
            print(f"    Doc ID: {citation.document_id} | Source: {citation.source}")
            print(f"    Excerpt: {citation.excerpt}...")
        print("=" * 50)

    except Exception as e:
        logger.exception("Failed to run generation", error=str(e))
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
