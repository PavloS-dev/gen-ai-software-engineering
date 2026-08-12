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

---

# Homework 7 — context7 queries for the microservices + gateway extension

Documented while building `services/`, `gateway/`, and `demo.sh`.

## Query 3: FastAPI — several independent app instances, one per microservice

- **Search**: "running multiple independent FastAPI app instances with uvicorn on separate ports,
  app factory function returning FastAPI"
- **context7 library ID**: `/websites/fastapi_tiangolo`
- **Result used**: A `FastAPI()` instance is an ordinary object, so a module can build and return
  one from a helper and a caller can point uvicorn at it as `module:app`. `uvicorn.run(app, host=...,
  port=...)` inside an `if __name__ == "__main__":` block starts that one app directly, and the block
  is skipped when the module is imported instead (e.g. by tests) — so the same file works both as a
  runnable service and as an importable app object. The docs' `app.mount("/subapi", subapi)`
  sub-application pattern was the alternative we rejected: mounting would put all four stages in one
  process, which is the opposite of independently deployable.
- **Applied**: `services/common.py` has `make_service_app(service_name) -> FastAPI`, which builds the
  app (titled `Pipeline stage: <name>`) and attaches the shared `GET /health` endpoint;
  `services/validator_service.py`, `fraud_service.py`, `compliance_service.py`, and
  `rule_engine_service.py` each call it once at module level to get their own `app`. Each also carries
  the `if __name__ == "__main__": uvicorn.run(app, host="127.0.0.1", port=800X)` block (8001–8004), and
  `demo.sh` launches them the other way — `uvicorn services.validator_service:app --port 8001` etc. —
  as four separate processes. Because they're plain importable app objects, `tests/test_services.py`
  drives each one with `TestClient(validator_app)` and friends without starting a server.

## Query 4: httpx — `MockTransport` for testing the gateway without real network calls

- **Search**: "MockTransport with a handler function to mock responses in tests without real
  network"
- **context7 library ID**: `/encode/httpx`
- **Result used**: `httpx.MockTransport(handler)` takes a callable that receives the outgoing
  `httpx.Request` and returns an `httpx.Response` (e.g. `httpx.Response(200, json={...})`), and it is
  passed to the client as `httpx.Client(transport=transport)`. Because the substitution happens at the
  transport layer, the client is otherwise the real thing — URL building, JSON encoding, status codes,
  and timeouts all behave normally, and the handler can branch on `request.url` to serve different
  responses per host.
- **Applied**: `gateway/client.py`'s `call_service(client, base_url, context)` deliberately takes the
  `httpx.Client` as a parameter instead of creating one, and `gateway/app.py` exposes its single
  module-level client through `get_client()` — that's the seam. `tests/test_gateway.py` defines
  `_mock_client(handler)` returning `httpx.Client(transport=httpx.MockTransport(handler))` and passes
  it straight into `pipeline_runner.run_transaction(...)`, with handlers that dispatch on
  `str(request.url)` (`http://validator`, `http://fraud`, `http://compliance`) to return per-stage
  payloads. That covers the whole spec walk — context merging, the `terminal: true` short-circuit, and
  a later step's `status` overriding an earlier one — with no ports bound and no stage services
  running. The same mechanism covers `gateway/client.py`'s error paths:
  `_mock_client(lambda r: httpx.Response(500, text="boom"))` proves a non-2xx becomes a
  `ServiceCallError`, and a handler that itself raises `httpx.ConnectError` proves a transport-level
  `httpx.HTTPError` does too — the gateway's own `502` mapping is then tested separately by
  monkeypatching `gateway.pipeline_runner.call_service`.

## Query 5: FastAPI — `Body()` for a raw dict payload with no Pydantic model

- **Search**: "Body() parameter to receive a raw dict payload without a Pydantic model"
- **context7 library ID**: `/websites/fastapi_tiangolo`
- **Result used**: A request body can be declared as an arbitrary dictionary with a plain `dict` type
  hint when the valid field names aren't known ahead of time ("Bodies of arbitrary dicts"), and
  `Body(...)` lets a parameter be read from the request body directly without wrapping it in a
  Pydantic model ("Body — Without Pydantic"). Both keep the endpoint in FastAPI's normal
  validation/serialization path and visible in `/docs`.
- **Applied**: `gateway/app.py` uses `spec: dict[str, Any] = Body(...)` on `PUT /pipeline-spec` and
  `record: dict[str, Any] = Body(...)` on `POST /transactions`. Both payloads are user-editable data
  whose shape is intentionally open — the spec is the same JSON a human edits in
  `config/pipeline-spec.json`, and a transaction record may carry arbitrary `metadata` — so a fixed
  Pydantic model would have been the wrong contract. Spec validation is instead done explicitly by
  `gateway/pipeline_spec.py`'s `validate_spec()`, whose `InvalidSpecError` the endpoint maps to a
  `400`; transaction-record validation stays where it always was, in the validator microservice.
