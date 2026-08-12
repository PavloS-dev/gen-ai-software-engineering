"""The step executor: walks the dynamic spec and calls each stage's HTTP
microservice in order. This is *all* the gateway does — no business logic
lives here. Every stage (validator, fraud_detector, compliance, rule_engine)
is an equally "dumb" HTTP call from the gateway's point of view; what makes
the pipeline configurable is purely `config/pipeline-spec.json`'s step order
and enabled flags (see `gateway/pipeline_spec.py`).

One `context` dict is threaded through every step and merged with each
step's response under its own name — that's what lets steps be reordered,
disabled, or replaced by another URL without any code change here.
"""

from __future__ import annotations

from typing import Any

import httpx

from gateway.client import call_service
from gateway.pipeline_spec import enabled_steps


def run_transaction(record: dict[str, Any], spec: dict[str, Any], client: httpx.Client) -> dict[str, Any]:
    """Run one transaction through every enabled step of `spec`, in order.

    Returns the full result dict ready to persist to `shared/results/`: the
    original record fields (with `amount` normalized to the validator's
    Decimal-safe string), one key per step holding that step's raw response,
    plus `status`/`reason`/`stage_reached` reflecting the last step that made
    a decision. Mirrors `orchestrator.py`'s per-transaction result shape so
    `frontend/` and `mcp/server.py` keep reading it unchanged.
    """
    context: dict[str, Any] = {"record": dict(record)}
    status: str | None = None
    reason: str | None = None
    stage_reached: str | None = None

    for step in enabled_steps(spec):
        name = step["name"]
        response = call_service(client, step["url"], context)
        context[name] = response

        if name == "validator" and response.get("valid") and "amount" in response:
            context["record"]["amount"] = response["amount"]

        if response.get("status"):
            status, reason, stage_reached = response["status"], response.get("reason"), name

        if response.get("terminal"):
            break

    if status is None:
        # No step made a decision (e.g. the spec ran only fraud scoring with
        # no compliance/rule step) — default to approved, same as
        # `check_compliance`'s own "otherwise approve" fallback.
        status, reason, stage_reached = "approved", None, stage_reached or "gateway"

    result = {**context["record"], "status": status, "reason": reason, "stage_reached": stage_reached}
    for step in spec["steps"]:
        if step["name"] in context:
            result[step["name"]] = context[step["name"]]
    return result
