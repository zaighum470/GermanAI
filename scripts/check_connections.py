"""CLI: verify that GermanAI can reach Supabase and Groq.

Usage (from the project root, with the venv active):

    python scripts/check_connections.py

Exit code 0 means every check passed. No credentials are printed.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.health import run_checks
from backend.utils.logging import configure_logging
from config import APP_VERSION, get_settings


def main() -> int:
    if sys.version_info < (3, 11):
        print(f"FAIL  Python {sys.version.split()[0]} detected — 3.11+ is required")
        return 1

    settings = get_settings()
    configure_logging(settings.log_level)

    print(f"GermanAI v{APP_VERSION} - connectivity check ({settings.app_env})")
    print("-" * 62)

    checks = run_checks(settings)
    for check in checks:
        status = "OK  " if check.ok else "FAIL"
        latency = f" [{check.latency_ms} ms]" if check.latency_ms is not None else ""
        print(f"{status}  {check.name:<8} {check.detail}{latency}")

    print("-" * 62)
    failures = [check.name for check in checks if not check.ok]
    if failures:
        print("Action needed: " + ", ".join(failures))
        return 1

    print("All external services are reachable.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
