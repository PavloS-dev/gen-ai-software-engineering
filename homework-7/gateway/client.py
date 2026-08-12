"""Thin httpx wrapper for calling a stage microservice's `/process` endpoint.

Kept as its own module (rather than inlined in the rule engine) so tests can
swap in an `httpx.Client(transport=httpx.MockTransport(...))` without any
real sockets — see `tests/test_gateway.py`.
"""

from __future__ import annotations

from typing import Any

import httpx

DEFAULT_TIMEOUT = 5.0


class ServiceCallError(RuntimeError):
    """Raised when a stage microservice is unreachable or returns a non-2xx
    response — the gateway turns this into a `502` rather than a `500`, since
    the failure is in a downstream service, not the gateway itself.
    """


def call_service(client: httpx.Client, base_url: str, context: dict[str, Any]) -> dict[str, Any]:
    """POST `{"context": context}` to `{base_url}/process` and return the
    parsed JSON response body.
    """
    try:
        response = client.post(f"{base_url}/process", json={"context": context}, timeout=DEFAULT_TIMEOUT)
    except httpx.HTTPError as exc:
        raise ServiceCallError(f"could not reach service at {base_url}: {exc}") from exc

    if response.status_code >= 400:
        raise ServiceCallError(f"service at {base_url} returned {response.status_code}: {response.text}")

    return response.json()
