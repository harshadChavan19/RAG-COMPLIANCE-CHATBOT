"""CLI entry point for launching the FastAPI web server using Uvicorn."""

from __future__ import annotations

import argparse
import sys
import uvicorn


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the RAG Compliance Chatbot FastAPI Web Server."
    )
    parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Host interface to bind server to (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port number to run server on (default: 8000)",
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable hot-reloading for local development",
    )
    args = parser.parse_args()

    try:
        print(f"Starting server on http://{args.host}:{args.port}")
        uvicorn.run(
            "phase_8_orchestration.api.main:app",
            host=args.host,
            port=args.port,
            reload=args.reload,
        )
    except Exception as e:
        print(f"Failed to start server: {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
