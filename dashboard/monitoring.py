"""Bounded service telemetry, independent of research results."""
from time import perf_counter

from fastapi import HTTPException
from fastapi.responses import Response
from prometheus_client import (
    CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Gauge, Histogram, generate_latest,
)

from dashboard.evidence import load_evidence


def checked_evidence():
    """A bad archive must fail closed without exposing filesystem details."""
    try:
        return load_evidence()
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
        raise HTTPException(status_code=503, detail="Evidence unavailable") from exc


def ready():
    try:
        checked_evidence()
    except HTTPException:
        return 0
    return 1


# Do not export process metadata, untrusted URLs, parameters, IDs or research data.
REGISTRY = CollectorRegistry()
Gauge("safetylens_evidence_ready", "Archived evidence passes the API checks.",
      registry=REGISTRY).set_function(ready)
REQUESTS = Counter("safetylens_requests", "Dashboard GET responses by status class.",
                   ("route", "status_class"), registry=REGISTRY)
DURATION = Histogram("safetylens_request_duration_seconds", "Dashboard GET response time.",
                     ("route",), registry=REGISTRY)
ROUTES = {
    "/health": "health", "/api/v1/evidence": "evidence",
    "/api/v1/export/json": "json", "/api/v1/export/markdown": "markdown",
}


def metrics():
    return Response(generate_latest(REGISTRY), headers={"Content-Type": CONTENT_TYPE_LATEST})


class ObserveRequests:
    """Measure the complete ASGI response, including failures before headers."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        route = ROUTES.get(scope.get("path"))
        if scope["type"] != "http" or scope["method"] != "GET" or route is None:
            return await self.app(scope, receive, send)

        started = perf_counter()
        status = 500

        async def record_status(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, record_status)
        finally:
            REQUESTS.labels(route, f"{status // 100}xx").inc()
            DURATION.labels(route).observe(perf_counter() - started)
