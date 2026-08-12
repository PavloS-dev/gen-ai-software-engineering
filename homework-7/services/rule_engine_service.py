"""Rule-engine microservice: HTTP wrapper around
`pipeline.rule_engine.evaluate_rules`. This is the "New Agent" stage — a
configurable rule engine — running as its own independently-deployable
microservice, exactly like validator/fraud/compliance. The gateway doesn't
know or care that this step is "different": it's just another URL in
`config/pipeline-spec.json` that gets called with the current context and
returns a partial update.

Rules are read fresh from `config/rules.json` (or `RULES_PATH` if set) on
every request, so editing that file changes behavior on the next call — no
restart needed, matching the "dynamic spec" requirement.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from pipeline.rule_engine import evaluate_rules, load_rules  # noqa: E402
from services.common import make_service_app  # noqa: E402

RULES_PATH = Path(os.environ.get("RULES_PATH", PROJECT_ROOT / "config" / "rules.json"))

app = make_service_app("rule_engine")


@app.post("/process")
def process(payload: dict[str, Any]) -> dict[str, Any]:
    """Evaluate `config/rules.json` against `payload["context"]`.

    Returns `{"triggered": [rule_id, ...]}`, plus `status`/`reason` if a
    triggered rule's action is `override_status`.
    """
    context = payload["context"]
    rules = load_rules(RULES_PATH)
    return evaluate_rules(context, rules)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8004)
