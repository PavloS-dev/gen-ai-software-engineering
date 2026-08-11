# Screenshots

Required screenshots for the Homework 6 capstone submission:

- ✅ `pipeline-run.png` — full output of `python orchestrator.py` (real run captured; rendered as a
  terminal-style image from the actual `stdout` of a live run — see `research-notes.md`/git history
  for the raw JSON if you want to compare byte-for-byte)
- ✅ `frontend.png` — the FastAPI dashboard at `http://127.0.0.1:8000/`, captured live after a real
  pipeline run
- ✅ `test-coverage.png` — the `pytest --cov-report=html` coverage report (`htmlcov/index.html`),
  100% coverage, captured live
- ✅ `hook-trigger.png` — the coverage-gate hook (`scripts/coverage_gate_hook.py`) blocking a
  simulated `git push` after coverage was deliberately dropped below 80%; rendered as a
  terminal-style image from the actual captured stdout/exit code of that run
- ⬜ `skill-run-pipeline.png` — **capture this yourself**: open Claude Code with `homework-6/` as
  the project root and run `/run-pipeline`, then screenshot the interaction. This has to come from
  your own Claude Code session since it's a screenshot of the assistant UI, not something
  reproducible from the terminal alone.
- ⬜ `mcp-interaction.png` — **capture this yourself**: with `.mcp.json` loaded (restart Claude
  Code or run `/mcp` to reconnect), run a context7 query (e.g. ask about a FastAPI or FastMCP
  pattern — see `research-notes.md` for two already-documented examples) and call one of the
  custom `pipeline-status` tools (e.g. "use list_pipeline_results"). Screenshot both in the same
  Claude Code session.

The first four were generated and verified while building this homework (see `HOWTORUN.md` for how
to reproduce each one). The last two need to come from your own Claude Code session since they show
the assistant UI itself.
