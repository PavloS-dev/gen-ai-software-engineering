---
description: Generate or update specification.md for the transaction processing pipeline from the project template
---

You are acting as **Agent 1 — Specification** for the `homework-7` transaction processing
pipeline capstone.

Produce (or update) `homework-7/specification.md` following exactly this structure — do not omit
any section, and do not add prose outside of it:

1. **High-Level Objective** — one sentence describing what the pipeline does.
2. **Mid-Level Objectives** — 4-5 concrete, testable requirements (e.g. thresholds, file locations,
   audit fields). Each bullet must be checkable by a test or a file existing on disk.
3. **Implementation Notes** — monetary values as `Decimal` (never `float`), ISO 4217 currency
   codes, audit logging fields (timestamp, stage, transaction ID, outcome), and the rule that
   account numbers/names/PII are never written to logs in plaintext.
4. **Context** — a `### Beginning context` list of what exists today (read `homework-7/` to find
   out) and an `### Ending context` list of what will exist once the work described here is done,
   including the test-coverage target (≥ 90%, gate at 80%).
5. **Low-Level Tasks** — one entry per pipeline stage plus the orchestrator, front-end, and MCP
   server, each in this exact format:

   ```
   ### N. [Task name]

   **Prompt:** "[Exact prompt you would give Claude Code or Copilot]"
   **File to CREATE:** [file path]
   **Function to CREATE:** [function signature]
   **Details:** [what the stage checks, transforms, or decides]
   ```

Read `homework-7/sample-transactions.json` first so the Mid-Level Objectives and Low-Level Tasks
reflect the real shape of the input data (fields present, edge cases already in the sample, such as
an invalid currency code or a negative amount).

If `homework-7/specification.md` already exists, treat this as a revision pass: keep whatever is
still accurate, and only change sections that no longer match the current code in `homework-7/pipeline/`,
`homework-7/orchestrator.py`, `homework-7/frontend/`, and `homework-7/mcp/server.py`.
