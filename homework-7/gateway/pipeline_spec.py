"""The dynamic pipeline spec: load/validate/save `config/pipeline-spec.json`.

Every module in the pipeline — validator, fraud_detector, compliance, and the
rule_engine — is an independent HTTP microservice. The spec is just an
ordered list of `{"name", "url", "enabled"}` steps; the gateway's only job is
to call them in that order and pass context between them (see
`gateway/pipeline_runner.py`). There's no ORM-style model class to keep in
sync with the JSON shape — just a loader, a validator, and a writer, matching
the rest of this project's "stages take a dict, return a dict" convention
(see `agents.md`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SPEC_PATH = PROJECT_ROOT / "config" / "pipeline-spec.json"


class InvalidSpecError(ValueError):
    """Raised when a pipeline spec fails validation — kept distinct from a
    bare ValueError so the gateway can turn it into a 400 instead of a 500.
    """


def validate_spec(spec: dict[str, Any]) -> None:
    """Raise `InvalidSpecError` if `spec` isn't a well-formed pipeline spec.

    Deliberately strict: a spec is only ever accepted here or at `PUT
    /pipeline-spec` — a malformed spec that made it into the running gateway
    would fail per-transaction instead of being rejected up front.
    """
    steps = spec.get("steps")
    if not isinstance(steps, list) or not steps:
        raise InvalidSpecError("spec must have a non-empty 'steps' list")

    names = set()
    for step in steps:
        if not isinstance(step, dict):
            raise InvalidSpecError(f"each step must be an object, got {step!r}")
        name = step.get("name")
        if not name or not isinstance(name, str):
            raise InvalidSpecError(f"step missing a string 'name': {step!r}")
        if name in names:
            raise InvalidSpecError(f"duplicate step name: {name!r}")
        names.add(name)

        if not step.get("url"):
            raise InvalidSpecError(f"step '{name}' is missing 'url'")


def load_spec(path: Path = DEFAULT_SPEC_PATH) -> dict[str, Any]:
    """Load and validate the pipeline spec from `path`."""
    spec = json.loads(path.read_text(encoding="utf-8"))
    validate_spec(spec)
    return spec


def save_spec(spec: dict[str, Any], path: Path = DEFAULT_SPEC_PATH) -> None:
    """Validate and persist `spec` to `path` — used by `PUT /pipeline-spec`
    so a hot-swapped spec survives a gateway restart too.
    """
    validate_spec(spec)
    path.write_text(json.dumps(spec, indent=2), encoding="utf-8")


def enabled_steps(spec: dict[str, Any]) -> list[dict[str, Any]]:
    """Return `spec['steps']` filtered to enabled ones, in spec order —
    this is the one place "mixing" the pipeline happens: reordering,
    disabling, or inserting a step in `config/pipeline-spec.json` (or via
    `PUT /pipeline-spec`) is all this function ever sees.
    """
    return [step for step in spec["steps"] if step.get("enabled", True)]
