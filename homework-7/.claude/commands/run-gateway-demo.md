---
description: Run the dynamic microservices pipeline demo end-to-end and summarize the result
---

Run the Droids Final Project gateway/microservices demo end-to-end.

Steps:
1. Check that `homework-7/demo.sh` exists and is executable. If it isn't executable, run
   `chmod +x homework-7/demo.sh` first.
2. Run it from the `homework-7` directory: `./demo.sh`. This starts the four stage microservices
   (validator, fraud_detector, compliance, rule_engine) plus the gateway, waits for their health
   checks, submits every transaction in `sample-transactions.json` through the gateway's REST API,
   and tears everything down when finished.
3. Report the loaded pipeline spec (which steps ran, in what order, and whether any were disabled)
   from the script's own printed output.
4. Report the summary counts (`approved` / `requires_review` / `rejected`) and the rejection table,
   same as `/run-pipeline` does for the file-based baseline.
5. Confirm the script's cleanup ran (no leftover `uvicorn` processes) — the script's own trap
   handles this, but call it out if the script exited with a non-zero status instead of its normal
   teardown message.

If the run fails (a service never becomes healthy, or a non-zero exit code), show the relevant
`logs/<service>.log` contents and do not fabricate a summary — report the failure clearly instead.
