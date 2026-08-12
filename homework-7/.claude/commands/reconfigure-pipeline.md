---
description: Hot-swap the pipeline spec at runtime and prove the pipeline actually changed behavior
---

Demonstrate that `config/pipeline-spec.json` is a *live*, hot-swappable configuration, not just
data read once at gateway startup.

Steps:
1. Confirm the gateway is reachable: `curl -s http://127.0.0.1:8080/health`. If it isn't, tell the
   user to start it first (`./demo.sh`, or the manual steps in `HOWTORUN.md` §3) and stop.
2. Fetch and show the current spec: `curl -s http://127.0.0.1:8080/pipeline-spec`.
3. Run the pipeline once with the current spec (`curl -s -X POST http://127.0.0.1:8080/pipeline/run`)
   and record the `counts` from the response — this is the "before" baseline.
4. Build a modified spec — by default, disable the `compliance` step (set its `"enabled"` to
   `false`), unless the user asked for a different change (e.g. reordering steps, disabling a
   different step, or pointing a step at a different URL).
5. Apply it without restarting anything: `curl -s -X PUT http://127.0.0.1:8080/pipeline-spec -H
   'Content-Type: application/json' -d '<the modified spec>'`.
6. Run the pipeline again (`POST /pipeline/run`) and record the new `counts` — the "after" result.
7. Report both count sets side by side and call out what changed (e.g. "disabling compliance moved
   both `requires_review` transactions to `approved`") — this is the proof that the spec is dynamic.
8. Restore the original spec from `config/pipeline-spec.json` via another `PUT /pipeline-spec` so
   the gateway is left in its default configuration when you're done, and re-run the pipeline once
   more to confirm the counts are back to baseline.

Do not edit `config/pipeline-spec.json` on disk directly for this demo — use `PUT /pipeline-spec`
so the change is visibly a runtime API call, not a file edit that would need a restart to take
effect.
