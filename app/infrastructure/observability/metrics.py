from __future__ import annotations

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

REQUEST_COUNT = Counter(
    "sherpa_http_requests_total",
    "Nombre total de requêtes HTTP",
    ["method", "path", "status"],
)

REQUEST_LATENCY = Histogram(
    "sherpa_http_request_duration_seconds",
    "Durée des requêtes HTTP en secondes",
    ["method", "path"],
)

BREAKER_STATE = Gauge(
    "sherpa_circuit_breaker_state",
    "État du circuit breaker (0=closed, 1=half-open, 2=open)",
    ["name"],
)

BREAKER_TRIPS = Counter(
    "sherpa_circuit_breaker_trips_total",
    "Nombre de fois que le circuit breaker est passé à open",
    ["name"],
)

CACHE_HITS = Counter(
    "sherpa_cache_hits_total",
    "Nombre de hits dans le cache",
    ["cache"],
)

CACHE_MISSES = Counter(
    "sherpa_cache_misses_total",
    "Nombre de misses dans le cache",
    ["cache"],
)

RATE_LIMIT_BLOCKED = Counter(
    "sherpa_rate_limit_blocked_total",
    "Nombre de requêtes bloquées par le rate limiter",
    ["limiter"],
)


def observe_request(method: str, path: str, status: int, duration_seconds: float) -> None:
    REQUEST_COUNT.labels(method=method, path=path, status=str(status)).inc()
    REQUEST_LATENCY.labels(method=method, path=path).observe(duration_seconds)


def render_metrics() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
