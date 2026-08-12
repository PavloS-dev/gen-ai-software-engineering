# Transaction Processing Pipeline — Specification

> Ingest the information from this file, implement the Low-Level Tasks, and generate the code that will satisfy the High and Mid-Level Objectives.

## 1. High-Level Objective

Build a file-based, multi-stage transaction processing pipeline that ingests raw banking transactions, validates them, scores them for fraud risk, and runs a compliance check, producing an auditable trail of accepted, rejected, and review-flagged outcomes.

## 2. Mid-Level Objectives

- Every transaction is validated for required fields, a positive decimal amount, and an ISO 4217 currency code before any further processing.
- Transactions with an amount ≥ $10,000 (in USD-equivalent terms, amount compared directly per the stored currency) are flagged for fraud review and carry a numeric risk score (0–100) plus a risk level (`low` / `medium` / `high`).
- Transactions rejected at any stage are written to `shared/results/<transaction_id>.json` with a `status: "rejected"` and a human-readable `reason` field — the pipeline never silently drops a record.
- Every pipeline stage logs an audit entry (ISO 8601 timestamp, stage name, transaction ID, outcome) without ever writing account numbers, names, or other PII in plaintext.
- After a full run, `shared/results/_summary.json` reports totals (processed / approved / rejected / requires_review) and rejection reasons, and is what the front-end and the MCP server read from.

## 3. Implementation Notes

- **Monetary values**: all amounts are parsed and compared with Python's `decimal.Decimal`, constructed from the original string — never `float` — to avoid binary floating-point rounding errors.
- **Currency codes**: validated against a fixed ISO 4217 allow-list (`pipeline/currency.py`); unknown codes (e.g. `XYZ`) are rejected.
- **Logging**: `pipeline/audit.py` provides a single `log_event(stage, transaction_id, outcome, detail=None)` helper used by every stage; it writes structured JSON lines to `shared/audit.log` with timestamp, stage, transaction ID, and outcome only.
- **PII**: `source_account` / `destination_account` / free-text `description` are never written to the audit log or console output; result files retain them only because they are required to trace a transaction back to its source records, and are treated as sensitive if this pipeline were exposed externally.
- **Idempotency**: each stage reads a message from `shared/processing/`, and re-running the orchestrator is safe because directories are cleared at the start of a run (`/run-pipeline` skill step 2).
- **Language/stack**: Python 3.11+, FastAPI (front-end + optional API), FastMCP (custom MCP server), pytest + pytest-cov (tests, ≥ 90% target / 80% hard gate).

## 4. Context

### Beginning context
- `sample-transactions.json` — 8 raw transaction records (transfers, wire transfers, a refund), including two deliberately invalid records (`TXN006` has currency `XYZ`; `TXN007` has a negative amount) to exercise the rejection path.
- Empty `shared/{input,processing,output,results}/` directories.

### Ending context
- `pipeline/validator.py`, `pipeline/fraud_detector.py`, `pipeline/compliance.py`, `pipeline/currency.py`, `pipeline/audit.py`, `pipeline/messages.py`
- `orchestrator.py` that wires the three stages together over the file-based protocol
- `frontend/` — FastAPI dashboard showing run status, pass/fail counts, and rejection reasons
- `mcp/server.py` — FastMCP server exposing `get_transaction_status`, `list_pipeline_results`, and the `pipeline://summary` resource
- `tests/` — unit tests per stage + one integration test, ≥ 90% coverage
- `shared/results/*.json` — one file per transaction plus `_summary.json`, all valid JSON
- Test coverage ≥ 90% (hard gate at 80%, enforced by a Claude Code hook on `git push`)

## 5. Low-Level Tasks

### 1. Currency & shared message helpers

**Prompt:** "Create `pipeline/currency.py` with an ISO 4217 allow-list and an `is_valid_currency(code: str) -> bool` helper, and `pipeline/messages.py` with a `build_message(source_stage, target_stage, data)` helper that returns the standard envelope (`message_id` as `uuid4`, ISO 8601 `timestamp`, `message_type: "transaction"`)."

**File to CREATE:** `pipeline/currency.py`, `pipeline/messages.py`
**Function to CREATE:** `is_valid_currency(code: str) -> bool`, `build_message(source_stage: str, target_stage: str, data: dict) -> dict`
**Details:** Currency list covers at least USD, EUR, GBP, JPY, CAD, AUD, CHF, CNY. `build_message` must not mutate the input `data` dict.

### 2. Validation stage

**Prompt:** "Create `pipeline/validator.py` with `validate_transaction(record: dict) -> dict` that checks required fields (`transaction_id`, `timestamp`, `source_account`, `destination_account`, `amount`, `currency`, `transaction_type`), parses `amount` as a positive `Decimal`, and validates `currency` via `pipeline/currency.py`. Return a dict with `valid: bool`, and `reason` when invalid."

**File to CREATE:** `pipeline/validator.py`
**Function to CREATE:** `validate_transaction(record: dict) -> dict`
**Details:** Reject missing/empty required fields, non-numeric or non-positive amounts (a negative or zero amount is invalid regardless of `transaction_type`), and unknown currency codes. On success, attach a `Decimal`-safe string-formatted `amount` back onto the record.

### 3. Fraud detection stage

**Prompt:** "Create `pipeline/fraud_detector.py` with `score_fraud_risk(record: dict) -> dict` that computes a 0–100 risk score from three factors — high value (amount ≥ $10,000, +40), unusual timing (transaction hour in UTC between 00:00–05:00, +25), and cross-border (transaction currency's home country/countries, per a small lookup table, do not include `metadata.country`, +20) — and derives `risk_level` (`high` ≥ 60, `medium` ≥ 30, else `low`) plus `flagged_for_review` (true when amount ≥ $10,000 or `risk_level == 'high'`)."

**File to CREATE:** `pipeline/fraud_detector.py`
**Function to CREATE:** `score_fraud_risk(record: dict) -> dict`
**Details:** Return `{risk_score, risk_level, flagged_for_review, factors: [str, ...]}`. Never raise on missing `metadata`; treat missing country as "unknown" (not cross-border).

### 4. Compliance stage

**Prompt:** "Create `pipeline/compliance.py` with `check_compliance(record: dict, fraud_result: dict) -> dict` that rejects transactions whose `metadata.country` is on a small restricted-country list, routes `flagged_for_review=True` transactions to `requires_review` instead of auto-approving, and otherwise approves."

**File to CREATE:** `pipeline/compliance.py`
**Function to CREATE:** `check_compliance(record: dict, fraud_result: dict) -> dict`
**Details:** Return `{status: "approved" | "requires_review" | "rejected", reason: str | None}`. Restricted-country list is a module-level constant so it is easy to extend.

### 5. Orchestrator (file-based protocol)

**Prompt:** "Create `orchestrator.py` that sets up the `shared/` directories, loads `sample-transactions.json`, drives each record through validator → fraud_detector → compliance using the message envelope from `pipeline/messages.py`, writes rejected/approved/requires_review outcomes to `shared/results/<transaction_id>.json`, appends audit events via `pipeline/audit.py`, and writes `shared/results/_summary.json` with aggregate counts."

**File to CREATE:** `orchestrator.py`
**Function to CREATE:** `run_pipeline(input_path: Path, base_dir: Path) -> dict`
**Details:** `base_dir` defaults to `shared/` but must be overridable so tests can point it at `tmp_path`. Directories are created if missing. Function returns the summary dict it also persists.

### 6. Front-end dashboard

**Prompt:** "Create a FastAPI app under `frontend/` with a single dashboard page that shows the latest `shared/results/_summary.json`, a table of transaction outcomes with color-coded status badges and rejection reasons, and a button that POSTs to `/api/run` to trigger a fresh pipeline run."

**File to CREATE:** `frontend/app.py`, `frontend/static/index.html`
**Function to CREATE:** `get_summary()`, `run_pipeline_endpoint()`
**Details:** No build step required — plain HTML/CSS/JS served as a static file plus two small JSON API endpoints (`GET /api/summary`, `GET /api/results`, `POST /api/run`).

### 7. Custom MCP server

**Prompt:** "Create `mcp/server.py` using FastMCP with tool `get_transaction_status(transaction_id: str)`, tool `list_pipeline_results()`, and resource `pipeline://summary`, all reading from `shared/results/`."

**File to CREATE:** `mcp/server.py`
**Function to CREATE:** `get_transaction_status(transaction_id: str) -> dict`, `list_pipeline_results() -> dict`, `pipeline_summary() -> str`
**Details:** `get_transaction_status` returns a clear "not found" payload instead of raising when the transaction hasn't been processed yet.

## 6. Droids Final Project Extension: Dynamic Microservices Pipeline (Homework 7)

### 6.1 Objective

Turn the hardcoded, file-based three-stage pipeline into a reconfigurable network of independently deployable HTTP microservices behind a REST API gateway, without changing a single line of the stage logic in `pipeline/validator.py`, `pipeline/fraud_detector.py`, or `pipeline/compliance.py`. Which stages run, and in what order, becomes data (`config/pipeline-spec.json`) instead of Python; the business rules a new rule-engine stage applies become data too (`config/rules.json`).

### 6.2 Mid-Level Objectives

- Every pipeline stage runs as an independently deployable HTTP microservice exposing exactly `GET /health` and `POST /process` — `validator_service` (port 8001), `fraud_service` (8002), `compliance_service` (8003), and the new `rule_engine_service` (8004). Each is a thin wrapper around one unchanged pure function from `pipeline/`; the rule engine is a peer microservice, not special-cased anywhere.
- A new configurable rule engine (`pipeline/rule_engine.py`) evaluates declarative `{"if": {"field", "op", "value"}, "then": {"action", ...}}` rules loaded from `config/rules.json`, so new business logic is added by editing JSON — no Python change, and no restart, because rules are re-read on every `/process` call.
- The pipeline's step order and step selection are defined by `config/pipeline-spec.json` and can be hot-swapped at runtime via `PUT /pipeline-spec` without restarting the gateway or any service — the very next `POST /transactions` or `POST /pipeline/run` uses the new spec.
- The gateway (`gateway/`) is pure routing and persistence: it loads the spec, calls each enabled step's URL in order over HTTP, threads one `context` dict through them, and writes results. It contains no validation, scoring, compliance, or rule logic of its own.
- The gateway exposes a REST surface — `GET /health`, `GET /pipeline-spec`, `PUT /pipeline-spec`, `POST /transactions`, `POST /pipeline/run`, `GET /transactions/{transaction_id}`, `GET /summary` — and writes `shared/results/<transaction_id>.json` plus `shared/results/_summary.json` in the *same* shape `orchestrator.py` always did, so `frontend/` and `mcp/server.py` keep working unchanged.
- `./demo.sh` runs the whole system end-to-end with zero manual steps: reset `shared/`, start four stage services plus the gateway, poll every `/health`, submit the full `sample-transactions.json` batch through the gateway's REST API, print the outcome table, and tear all processes down on exit.

### 6.3 Implementation Notes

- **Context-merge contract**: the runner builds `context = {"record": <the transaction>}` and POSTs `{"context": context}` to `{step.url}/process` for each enabled step. Each step's parsed JSON response is merged back into `context` under that step's spec `name` (so `context["fraud_detector"]["risk_level"]`, `context["custom_rules"]["triggered"]`, etc.). Steps therefore read prior results by name and never call each other directly.
- **Step-response protocol**: a response with **no** `status` key means "not yet decided" and the pipeline continues. A response with `status` records `status` / `reason` / `stage_reached`, with later steps overriding earlier ones. A response with `terminal: true` short-circuits the walk immediately (the validator uses this on rejection). If no step ever set a `status`, the runner defaults to `approved` with `stage_reached` falling back to `"gateway"` — mirroring `check_compliance`'s "otherwise approve".
- **Steps are uniform**: the spec has no `type` field and no notion of a "special" step. A step is `{"name": str, "url": str, "enabled": bool}`; `validate_spec` requires a non-empty `steps` list, a unique non-empty string `name` per step, and a non-empty `url`, and `enabled_steps` filters to `step.get("enabled", True)` in spec order. That is the only place pipeline "mixing" happens.
- **Decimal-safe JSON boundary**: `validate_transaction` returns a `Decimal` amount, which is not JSON-serializable, so `validator_service` returns `str(result["amount"])` and the runner writes it back to `context["record"]["amount"]` — the same string-only convention `orchestrator.py` used across its file hop. `pipeline/rule_engine.py` re-coerces both sides of a comparison with `Decimal(str(x))` when both look numeric, so `"9999.99" >= "10000"` compares numerically rather than lexicographically, and falls back to as-is comparison for non-numeric operands (`in`, `not_in`, string `==`).
- **Missing fields are no-ops, not errors**: the rule engine's dotted-path lookup returns `None` for any missing segment and the rule is skipped, and `compliance_service` treats an absent `context["fraud_detector"]` as `{}`. This is what makes an arbitrarily reordered or partially disabled spec safe to run.
- **Failure mapping**: `gateway/client.py` raises `ServiceCallError` for an unreachable service or any response ≥ 400; the gateway turns that into a `502` (downstream failure), and an `InvalidSpecError` from `PUT /pipeline-spec` into a `400`.
- **Testability seam**: `call_service` and `run_transaction` both take the `httpx.Client` as an argument rather than creating one, and the gateway's single module-level client is reached only through `get_client()`. So the runner and client are tested by injecting `httpx.Client(transport=httpx.MockTransport(handler))`, the gateway's endpoints by monkeypatching `gateway.pipeline_runner.call_service` plus path constants onto `tmp_path`, and each service by `fastapi.testclient.TestClient` — no test binds a port.

### 6.4 Low-Level Tasks

### 8. Declarative rule engine (the new agent's logic)

**Prompt:** "Create `pipeline/rule_engine.py` — a pure, dependency-free evaluator for declarative rules. `load_rules(path)` reads a `config/rules.json`-shaped file and returns its `rules` list. `evaluate_rules(context, rules)` walks the rules in order, resolves each rule's `if.field` as a dotted path into `context`, compares with the operator in `if.op` against `if.value` using `Decimal` when both sides look numeric, and returns `{'triggered': [rule_id, ...]}` plus `status`/`reason` when a triggered rule's `then.action` is `override_status`. A field missing from `context` makes the rule a no-op instead of an error."

**File to CREATE:** `pipeline/rule_engine.py`
**Function to CREATE:** `load_rules(path: Path) -> list[dict[str, Any]]`, `evaluate_rules(context: dict[str, Any], rules: list[dict[str, Any]]) -> dict[str, Any]`
**Details:** Supported operators: `>=`, `<=`, `>`, `<`, `==`, `!=`, `in`, `not_in`, held in a module-level `_OPS` dict so adding one is a one-line change. `action: "annotate"` only records the rule id in `triggered`; `override_status` also sets `status` and `reason` (defaulting to `"custom rule '<id>' triggered"`), and the last matching override wins. No filesystem or network access outside `load_rules`.

### 9. Shared microservice app factory

**Prompt:** "Create `services/common.py` with `make_service_app(service_name)` that returns a `FastAPI` app titled `Pipeline stage: <name>` and already carrying a `GET /health` endpoint returning `{'service': service_name, 'status': 'ok'}` — everything identical across the stage services, so each service module is only its own domain logic."

**File to CREATE:** `services/common.py`
**Function to CREATE:** `make_service_app(service_name: str) -> FastAPI`
**Details:** `/health` is what `demo.sh` polls before sending traffic. No business logic and no `pipeline/` imports belong here.

### 10. Validator microservice

**Prompt:** "Create `services/validator_service.py`: a FastAPI app from `make_service_app('validator')` with `POST /process` that takes `{'context': {'record': {...}}}`, calls the unchanged `pipeline.validator.validate_transaction`, and returns `{'valid': True, 'amount': '<str>'}` on success or `{'valid': False, 'reason': ..., 'status': 'rejected', 'terminal': True}` on failure. Run under uvicorn on port 8001."

**File to CREATE:** `services/validator_service.py`
**Function to CREATE:** `process(payload: dict[str, Any]) -> dict[str, Any]`
**Details:** Inserts the project root on `sys.path` so `pipeline.*` imports resolve when uvicorn loads `services.validator_service:app`. The `Decimal` amount is stringified at the boundary. `status` is only present on rejection — a valid record deliberately carries no `status`, so it flows on to the next configured step. `terminal: True` short-circuits the runner so no later step sees a rejected record.

### 11. Fraud-detection microservice

**Prompt:** "Create `services/fraud_service.py`: a FastAPI app from `make_service_app('fraud_detector')` whose `POST /process` calls the unchanged `pipeline.fraud_detector.score_fraud_risk` on `payload['context']['record']` and returns its result verbatim. Run under uvicorn on port 8002."

**File to CREATE:** `services/fraud_service.py`
**Function to CREATE:** `process(payload: dict[str, Any]) -> dict[str, Any]`
**Details:** Returns `{risk_score, risk_level, flagged_for_review, factors}` and deliberately no `status` key — scoring alone never finalizes an outcome; that is left to whichever compliance or rule step the spec places after it.

### 12. Compliance microservice

**Prompt:** "Create `services/compliance_service.py`: a FastAPI app from `make_service_app('compliance')` whose `POST /process` calls the unchanged `pipeline.compliance.check_compliance(record, fraud_result)`, reading the prior risk result from `payload['context']['fraud_detector']` but tolerating its absence. Run under uvicorn on port 8003."

**File to CREATE:** `services/compliance_service.py`
**Function to CREATE:** `process(payload: dict[str, Any]) -> dict[str, Any]`
**Details:** Uses `context.get("fraud_detector") or {}` so a spec that reorders or disables the fraud step yields "not flagged" rather than a `KeyError`. Returns `{"status": ..., "reason": ...}` — the same shape `check_compliance` already returns, which is what makes it a decision-making step under the response protocol.

### 13. Rule-engine microservice (the new agent)

**Prompt:** "Create `services/rule_engine_service.py`: a FastAPI app from `make_service_app('rule_engine')` whose `POST /process` loads rules from `RULES_PATH` (env var, defaulting to `config/rules.json`) on every request and returns `evaluate_rules(payload['context'], rules)`. Run under uvicorn on port 8004."

**File to CREATE:** `services/rule_engine_service.py`
**Function to CREATE:** `process(payload: dict[str, Any]) -> dict[str, Any]`
**Details:** An ordinary microservice peer of the other three — the gateway calls it by URL like any other step (registered in the default spec under the step name `custom_rules`). Re-reading `config/rules.json` per request is what makes rule changes take effect without a restart; `RULES_PATH` exists so tests can point it at a `tmp_path` rule file.

### 14. Dynamic pipeline spec

**Prompt:** "Create `gateway/pipeline_spec.py` with `validate_spec`, `load_spec`, `save_spec`, `enabled_steps`, and an `InvalidSpecError(ValueError)`. The spec shape is `{'steps': [{'name', 'url', 'enabled'}, ...]}` — no ORM model class; validation must reject a missing/empty `steps` list, a non-dict step, a missing or non-string `name`, a duplicate `name`, and a missing `url`."

**File to CREATE:** `gateway/pipeline_spec.py`, `config/pipeline-spec.json`
**Function to CREATE:** `validate_spec(spec: dict[str, Any]) -> None`, `load_spec(path: Path = DEFAULT_SPEC_PATH) -> dict[str, Any]`, `save_spec(spec: dict[str, Any], path: Path = DEFAULT_SPEC_PATH) -> None`, `enabled_steps(spec: dict[str, Any]) -> list[dict[str, Any]]`
**Details:** `DEFAULT_SPEC_PATH` is `config/pipeline-spec.json`. `load_spec` validates on read and `save_spec` validates *before* writing, so an invalid spec never lands on disk. `InvalidSpecError` is distinct from a bare `ValueError` so the gateway can map it to `400` instead of `500`. The shipped default spec is `validator` (8001) → `fraud_detector` (8002) → `compliance` (8003) → `custom_rules` (8004), all enabled — behaviourally equivalent to homework-6's sequence plus the rule step.

### 15. Pipeline runner (step executor)

**Prompt:** "Create `gateway/pipeline_runner.py` with `run_transaction(record, spec, client)` that walks `enabled_steps(spec)` in order, POSTs the accumulated `context` to each step via `gateway/client.py`, merges each response into `context` under the step's name, tracks `status`/`reason`/`stage_reached` from any response carrying a `status`, and breaks immediately on `terminal: true`. Return the flattened result dict ready to persist — record fields, one key per executed step, plus `status`, `reason`, `stage_reached`."

**File to CREATE:** `gateway/pipeline_runner.py`
**Function to CREATE:** `run_transaction(record: dict[str, Any], spec: dict[str, Any], client: httpx.Client) -> dict[str, Any]`
**Details:** Copies the incoming record (`{"record": dict(record)}`) rather than mutating the caller's dict. After the validator step, writes the returned Decimal-safe `amount` string back onto `context["record"]`. Falls back to `status="approved"` when no step decided, with `stage_reached` defaulting to `"gateway"`. Contains **no** business logic: every step is an identical HTTP call, which is exactly why reordering, disabling, or repointing a step needs no change here. Output shape mirrors `orchestrator.py`'s per-transaction result so `frontend/` and `mcp/server.py` keep reading it unchanged.

### 16. Service client

**Prompt:** "Create `gateway/client.py` with `call_service(client, base_url, context)` that POSTs `{'context': context}` to `{base_url}/process` with a 5-second timeout and returns the parsed JSON body, raising a `ServiceCallError` on any `httpx.HTTPError` or any response status ≥ 400."

**File to CREATE:** `gateway/client.py`
**Function to CREATE:** `call_service(client: httpx.Client, base_url: str, context: dict[str, Any]) -> dict[str, Any]`
**Details:** `DEFAULT_TIMEOUT = 5.0`. Takes the `httpx.Client` as an argument rather than creating one, which is the seam that lets tests inject `httpx.MockTransport` and avoid real sockets. `ServiceCallError` messages name the failing `base_url` and include the downstream status and body so a broken step is identifiable from the gateway's `502` detail.

### 17. REST API gateway

**Prompt:** "Create `gateway/app.py`, a FastAPI app titled `Transaction Pipeline Gateway` on port 8080 with `GET /health`, `GET /pipeline-spec`, `PUT /pipeline-spec` (hot-swap, validated, persisted), `POST /transactions` (run one record through the current spec), `POST /pipeline/run` (run every record from `input_path`, defaulting to `sample-transactions.json`), `GET /transactions/{transaction_id}`, and `GET /summary`. Persist each result to `shared/results/<transaction_id>.json`, log an audit event per transaction, and rebuild `shared/results/_summary.json`. No business logic in this module."

**File to CREATE:** `gateway/app.py`
**Function to CREATE:** `health() -> dict`, `get_pipeline_spec() -> dict`, `put_pipeline_spec(spec: dict[str, Any] = Body(...)) -> dict`, `submit_transaction(record: dict[str, Any] = Body(...)) -> dict`, `run_full_pipeline(input_path: str | None = None) -> dict`, `get_transaction(transaction_id: str) -> dict`, `get_summary() -> dict`, `get_client() -> httpx.Client`
**Details:** `PUT /pipeline-spec` and `POST /transactions` take a raw `dict` body via `Body(...)` — the spec and transaction schemas are user-editable data, not fixed Pydantic models. `InvalidSpecError` → `400`; `ServiceCallError` → `502`; a missing result file → `404`; `GET /summary` with no `_summary.json` yet returns an empty summary (`total_processed: 0`) rather than erroring. Results get a `processed_at` stamp and go through `pipeline.audit.log_event(stage=stage_reached, ...)`, keeping the PII rule from §3 intact. One module-level `httpx.Client` is shared for connection pooling and exposed through `get_client()` for test substitution.

### 18. One-command end-to-end demo

**Prompt:** "Create `./demo.sh` that, with no arguments and no manual steps, resets `shared/`, starts the four stage microservices (8001–8004) and the gateway (8080) under uvicorn with logs in `logs/`, polls every `/health` until ready, runs `scripts/demo_client.py` against the gateway, and kills every process on exit. Put the HTTP half in `scripts/demo_client.py` as readable Python rather than a curl/jq heredoc."

**File to CREATE:** `demo.sh`, `scripts/demo_client.py`
**Function to CREATE:** `wait_for_health(gateway_url: str, timeout: float = 10.0) -> None`, `print_spec(gateway_url: str) -> None`, `run_and_report(gateway_url: str) -> dict`, `main() -> int`
**Details:** `demo.sh` uses `set -euo pipefail`, a `trap cleanup EXIT INT TERM` that kills every recorded PID, `$PYTHON` defaulting to `.venv/bin/python` with a clear error pointing at `HOWTORUN.md §1`, and a health poll capped at 40 tries × 0.25s per service. `scripts/demo_client.py` takes `--gateway-url` (default `http://127.0.0.1:8080`), prints the loaded spec with each step's on/off flag and URL, POSTs `/pipeline/run`, then prints per-status counts and a rejection table — so the run visibly reflects whatever spec is currently configured.

### 19. Front-end switch to the gateway

**Prompt:** "Change `frontend/app.py`'s `POST /api/run` so it POSTs to the gateway's `/pipeline/run` via `httpx` instead of calling `orchestrator.run_pipeline()` in-process. Leave everything else — the static dashboard, `GET /api/summary`, `GET /api/results` — untouched."

**File to CREATE:** *(modify)* `frontend/app.py`
**Function to CREATE:** `run_pipeline_endpoint()` *(rewired)*
**Details:** Gateway base URL comes from a `GATEWAY_URL` env var defaulting to `http://127.0.0.1:8080`. An `httpx.HTTPError` (including a non-2xx from `raise_for_status()`) becomes a `502 HTTPException` naming the unreachable gateway. Nothing downstream changes, because the gateway writes the same `shared/results/` files the dashboard already reads.
