# Screenshots

- `test_coverage.png` — the `pytest --cov=src --cov-report=html` report (`htmlcov/index.html`), 98% overall.
- `ui.png` — the running front-end's main ticket list, populated with real imported data (category/priority/status badges, filters).

Regenerate either at any time:

```bash
# coverage
./.venv/bin/pytest --cov=src --cov-report=html
open htmlcov/index.html   # then screenshot

# UI (with both dev servers running — backend on :8000, frontend on :5173)
open http://localhost:5173/   # then screenshot
```
