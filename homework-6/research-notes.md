# Research Notes — context7 queries

Documented while building `frontend/app.py` (Agent 2 — code generation) and `mcp/server.py`.

## Query 1: FastAPI — serving a static dashboard + JSON API together

- **Search**: "serve a static HTML file at the root path and a separate JSON API endpoint that
  triggers a long-running function"
- **context7 library ID**: `/websites/fastapi_tiangolo`
- **Result used**: `StaticFiles` mounted at `/static` (mounted apps are independent of the main
  app's routed endpoints), plus plain `@app.get()` / `@app.post()` path operations for the JSON
  API living alongside it.
- **Applied**: `frontend/app.py` mounts `frontend/static/` at `/static`, serves `index.html`
  directly from `GET /`, and keeps `/api/summary`, `/api/results`, `/api/run` as normal FastAPI
  path operations returning `dict`/`JSONResponse` — so the dashboard and the API don't collide,
  and the API stays visible in `/docs`.

## Query 2: FastMCP — defining a typed tool and a static-URI resource

- **Search**: "define a tool with a string argument and a resource with a static URI that both
  return data from local files"
- **context7 library ID**: `/prefecthq/fastmcp`
- **Result used**: Tools are plain Python functions decorated with `@mcp.tool()`, typed with
  standard annotations (`text: str`, `-> dict`), which FastMCP turns into the MCP tool schema
  automatically. Resources use `@mcp.resource("scheme://path")` and are read-only — the decorated
  function's return value becomes the resource content on each read.
- **Applied**: `mcp/server.py` uses `@mcp.tool()` for `get_transaction_status(transaction_id: str)`
  and `list_pipeline_results()`, both typed to return `dict` so FastMCP validates/serializes the
  response automatically, and `@mcp.resource("pipeline://summary")` for the read-only summary
  resource — no manual JSON encoding needed, matching the pattern from context7's docs.

## Applying findings to money handling (no context7 lookup needed)

`decimal.Decimal` is part of the Python standard library, not covered by a context7-indexed
package, so this one came from direct knowledge rather than a context7 query: amounts are always
constructed as `Decimal(str(amount_raw))` (never `Decimal(float)` or bare `float`) in
`pipeline/validator.py`, which is what prevents binary floating-point rounding errors like
`Decimal(0.1) == Decimal('0.1000000000000000055511151231257827021181583404541015625')`.
