---
description: Run the transaction processing pipeline end-to-end and summarize the results
---

Run the transaction processing pipeline end-to-end.

Steps:
1. Check that `homework-7/sample-transactions.json` exists. If it doesn't, stop and report that.
2. Clear `homework-7/shared/{input,processing,output,results}/` (delete their contents, keep the
   directories themselves — e.g. `.gitkeep` files should survive).
3. Run the pipeline from the `homework-7` directory:
   `python orchestrator.py` (use the project's virtualenv/interpreter if one is set up per
   `HOWTORUN.md`).
4. Read `homework-7/shared/results/_summary.json` and show a summary of results: total
   transactions processed, and counts of `approved` / `requires_review` / `rejected`.
5. Report any transactions with `status: "rejected"` or `status: "requires_review"`, including
   their `transaction_id` and `reason`, in a short table.

If the run fails (non-zero exit code or an exception), show the error and do not fabricate a
summary — report the failure clearly instead.
