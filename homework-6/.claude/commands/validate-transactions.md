---
description: Validate all transactions in sample-transactions.json without running the full pipeline
---

Validate all transactions in `homework-6/sample-transactions.json` without processing them through
the full pipeline (no fraud scoring, no compliance check, nothing written to `shared/results/`).

Steps:
1. Run the validator stage in dry-run mode from the `homework-6` directory:
   `python -m pipeline.validator --dry-run --input sample-transactions.json`
2. For each transaction, capture whether it is valid, and if not, why (missing field, non-positive
   amount, invalid currency, etc.).
3. Report: total count, valid count, invalid count, and the distinct reasons for rejection.
4. Show a table with columns `transaction_id | valid | reason` (reason blank when valid).

Do not modify any files under `homework-6/shared/` while doing this — dry-run mode must not write
anything to disk beyond stdout.
