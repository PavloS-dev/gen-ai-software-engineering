---
author: Pavlo Svyntsytskyi
version: 0.1.0
created: 2026-04-29T23:32:05+02:00
last-modified: 2026-07-28T19:04:43Z
---

# 🎧 Intelligent Customer Support System

A support ticket management system: a REST API (multi-format bulk import, rule-based
auto-classification, filtering, full CRUD) plus a Vue 3 front-end for agents — built
with FastAPI, SQLAlchemy, SQLite, and Vite.

> Built for Homework 2 of the AI-Assisted Development course. See `TASKS.md` for the
> assignment brief.

## Features

- **Ticket CRUD** — create, read, update, delete, with filtering by category, priority,
  status, customer, tag, and date range.
- **Multi-format bulk import** — CSV, JSON, and XML, each validated record-by-record so
  one bad row doesn't fail the whole batch. XML is parsed with `defusedxml` to avoid
  XXE.
- **Rule-based auto-classification** — deterministic keyword matching assigns category
  and priority with a confidence score, human-readable reasoning, and the keywords that
  drove the decision. Every classification is logged to a `classification_logs` table.
- **Front-end** (`frontend/`) — a Vue 3 + Vite single-page app for agents: browse/filter
  tickets, create/edit with client-side validation, view full ticket + classification
  detail, trigger auto-classify, and drive bulk import — all against the live API.
- **>85% test coverage** — 72 backend tests across API, model validation, all three
  importers, classification, integration workflows (including 25 concurrent requests),
  and performance smoke tests.

## Architecture

```mermaid
flowchart TB
    UI[Vue 3 SPA<br/>frontend/] -->|fetch, CORS| API[FastAPI app<br/>src/main.py]
    API --> Router[Tickets router<br/>src/routers/tickets.py]
    Router --> Importers[CSV / JSON / XML importers<br/>src/importers/]
    Router --> Classifier[Rule-based classifier<br/>src/classification.py]
    Router --> Repo[Repository layer<br/>src/repository.py]
    Repo --> ORM[SQLAlchemy models<br/>src/orm.py]
    ORM --> DB[(SQLite<br/>tickets.db)]
    Classifier --> Repo
```

See `docs/ARCHITECTURE.md` for sequence diagrams and design trade-offs.

## Getting started

```bash
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt

# run the API (http://localhost:8000, docs at /docs)
./.venv/bin/uvicorn src.main:app --reload
# or: demo/run.sh

# walk through every endpoint with curl (requires the server above running)
demo/sample-requests.sh
```

The app stores data in `tickets.db` (SQLite file, gitignored) next to `src/`. Override
the location with `DATABASE_URL` (e.g. `sqlite:///./other.db`). CORS is open (`*`) so
the front-end (or any local client) can call it directly.

## Front-end

A Vue 3 + Vite single-page app in `frontend/` for day-to-day ticket management: list +
filter, create/edit forms with client-side validation, ticket detail (including
classification results and metadata), an auto-classify trigger, and a bulk-import
screen for CSV/JSON/XML — all talking to the REST API above (no hardcoded data).

```bash
cd frontend
npm install
cp .env.example .env   # VITE_API_BASE_URL, defaults to http://localhost:8000

npm run dev      # dev server at http://localhost:5173 (requires the backend running)
npm run build    # production build to frontend/dist/
```

See `docs/screenshots/ui.png` for the ticket list in action.

## Running tests

```bash
./.venv/bin/pytest                                        # run the suite
./.venv/bin/pytest --cov=src --cov-report=term-missing    # with coverage
./.venv/bin/pytest --cov=src --cov-report=html            # HTML report in htmlcov/
```

See `docs/TESTING_GUIDE.md` for the full breakdown and manual testing checklist.

## Project structure

```
homework-2/
  src/
    main.py            FastAPI app + startup + CORS
    database.py         SQLAlchemy engine/session
    orm.py               Ticket + ClassificationLog models
    schemas.py           Pydantic request/response models
    repository.py        DB access layer
    classification.py    Rule-based category/priority engine
    importers/            CSV / JSON / XML parsers
    routers/tickets.py    All 7 endpoints
  tests/                 72 tests, see docs/TESTING_GUIDE.md
  frontend/              Vue 3 + Vite SPA (list, detail, create/edit, import)
    src/
      api/client.js       fetch wrapper for all 7 endpoints
      store/tickets.js     reactive state + actions
      views/                TicketListView, TicketDetailView, TicketFormView, ImportView
      router/, components/
  data/                  Sample + invalid ticket data (50 CSV / 20 JSON / 30 XML)
  scripts/generate_sample_data.py
  demo/                  run.sh, sample-requests.sh
  docs/                  API_REFERENCE.md, ARCHITECTURE.md, TESTING_GUIDE.md
```

## Documentation

- [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md) — every endpoint, schemas, curl examples
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — components, data flow, design decisions
- [`docs/TESTING_GUIDE.md`](docs/TESTING_GUIDE.md) — test pyramid, fixtures, manual checklist
