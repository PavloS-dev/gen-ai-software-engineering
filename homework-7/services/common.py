"""Shared FastAPI app factory for the pipeline microservices.

Every stage service (validator/fraud/compliance) is a thin HTTP wrapper around
one unchanged function from `pipeline/`. This module holds only what's
identical across all three — app construction and the health check — so each
service module stays a few lines of domain logic and nothing else.
"""

from __future__ import annotations

from fastapi import FastAPI


def make_service_app(service_name: str) -> FastAPI:
    """Create a FastAPI app for a pipeline microservice, with a standard
    `/health` endpoint that `demo.sh` and the gateway poll before sending
    real traffic.
    """
    app = FastAPI(title=f"Pipeline stage: {service_name}")

    @app.get("/health")
    def health() -> dict:
        return {"service": service_name, "status": "ok"}

    return app
