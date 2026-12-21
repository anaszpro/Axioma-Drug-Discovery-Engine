import logging
from time import perf_counter

from prometheus_client import CollectorRegistry, Counter, Histogram
from starlette.types import ASGIApp, Message, Receive, Scope, Send

REGISTRY = CollectorRegistry()
HTTP_REQUESTS = Counter(
    "axioma_http_requests_total",
    "HTTP requests handled by Axioma.",
    ("route", "status"),
    registry=REGISTRY,
)
HTTP_DURATION = Histogram(
    "axioma_http_request_duration_seconds",
    "Time spent handling HTTP requests in Axioma.",
    ("route",),
    registry=REGISTRY,
)
TRIAL_EXCLUSIONS = Counter(
    "axioma_trial_exclusions_total",
    "Successful evidence requests with a trial set aside.",
    registry=REGISTRY,
)
LOGGER = logging.getLogger("uvicorn.error")


def record_trial_exclusion(trial_id: str, included: int, removed: int) -> None:
    TRIAL_EXCLUSIONS.inc()
    LOGGER.info("trial_exclusion trial_id=%s included=%d removed=%d", trial_id, included, removed)


class RequestMetrics:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] == "/metrics":
            await self.app(scope, receive, send)
            return

        started = perf_counter()
        status = 500

        async def send_with_status(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_with_status)
        finally:
            route = getattr(scope.get("route"), "path", None) or "other"
            HTTP_REQUESTS.labels(route=route, status=str(status)).inc()
            HTTP_DURATION.labels(route=route).observe(perf_counter() - started)
