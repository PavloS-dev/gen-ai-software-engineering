"""Demo client for the gateway API — the part of `demo.sh` that talks HTTP.

Kept as a real, readable Python script (not a bash/curl/jq heredoc) so the
demo is easy to read, extend, and reuse outside of `demo.sh` — e.g. from a
notebook or another test.
"""

from __future__ import annotations

import argparse
import sys

import httpx

STATUS_ICON = {"approved": "✅", "requires_review": "⚠️ ", "rejected": "⛔"}


def wait_for_health(gateway_url: str, timeout: float = 10.0) -> None:
    import time

    start = time.monotonic()
    while time.monotonic() - start < timeout:
        try:
            response = httpx.get(f"{gateway_url}/health", timeout=1.0)
            if response.status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.3)
    raise SystemExit(f"gateway at {gateway_url} did not become healthy within {timeout}s")


def print_spec(gateway_url: str) -> None:
    spec = httpx.get(f"{gateway_url}/pipeline-spec", timeout=5.0).json()
    print("Loaded pipeline spec (config/pipeline-spec.json):")
    for step in spec["steps"]:
        flag = "on " if step.get("enabled", True) else "off"
        print(f"  [{flag}] {step['name']:<15} -> {step['url']}")
    print()


def run_and_report(gateway_url: str) -> dict:
    response = httpx.post(f"{gateway_url}/pipeline/run", timeout=30.0)
    response.raise_for_status()
    summary = response.json()

    print(f"Processed {summary['total_processed']} transactions:")
    for status, count in summary["counts"].items():
        print(f"  {STATUS_ICON.get(status, '•')} {status:<16} {count}")
    print()

    if summary["rejections"]:
        print(f"{'transaction_id':<15} {'status':<18} reason")
        print("-" * 70)
        for r in summary["rejections"]:
            print(f"{r['transaction_id']:<15} {r['status']:<18} {r['reason']}")
        print()

    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the demo transaction batch through the gateway API")
    parser.add_argument("--gateway-url", default="http://127.0.0.1:8080")
    args = parser.parse_args()

    wait_for_health(args.gateway_url)
    print_spec(args.gateway_url)
    run_and_report(args.gateway_url)
    return 0


if __name__ == "__main__":
    sys.exit(main())
