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
