---
name: python-observability
description: "Python observability patterns for structured logging (structlog), Prometheus metrics (Four Golden Signals), correlation IDs, and OpenTelemetry tracing. Use when instrumenting Python services or debugging production telemetry."
---

# Python Observability

Instrument Python services with structured logs, bounded-cardinality metrics, and distributed traces so production failures can be diagnosed without redeploying.

## 1. Structured Logging (`structlog`)

Emit JSON in production (human-readable console locally) with `contextvars` merged automatically:

```python
import logging
import structlog

def configure_logging(log_level: str = "INFO") -> None:
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(getattr(logging, log_level.upper())),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
```

**Semantic levels**: `DEBUG` (dev diagnostics) · `INFO` (normal lifecycle/request/job events, expected client errors like bad passwords) · `WARNING` (recoverable anomalies: retries, fallbacks, rate-limit thresholds) · `ERROR` (failures needing investigation). Never log expected user errors at `ERROR`.

## 2. Correlation IDs & Timed Operations

Bind request context at ingress (clearing `contextvars` first so prior requests cannot leak) and forward `X-Correlation-ID` to downstream HTTP calls:

```python
from contextlib import contextmanager
from contextvars import ContextVar
import time, uuid
import structlog

correlation_id: ContextVar[str] = ContextVar("correlation_id", default="")
logger = structlog.get_logger()

async def correlation_middleware(request, call_next):
    cid = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(correlation_id=cid)
    token = correlation_id.set(cid)
    try:
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = cid
        return response
    finally:
        correlation_id.reset(token)

@contextmanager
def timed_operation(name: str, **fields):
    start = time.perf_counter()
    try:
        yield
    except Exception as e:
        logger.error("operation_failed", operation=name, duration_ms=round((time.perf_counter() - start) * 1000, 2), error_type=type(e).__name__, error=str(e), **fields)
        raise
    else:
        logger.info("operation_completed", operation=name, duration_ms=round((time.perf_counter() - start) * 1000, 2), **fields)
```

Propagate outbound: `headers={"X-Correlation-ID": correlation_id.get()}`.

## 3. Prometheus Metrics (Four Golden Signals)

Track **Latency** (`Histogram`), **Traffic** (`Counter`), **Errors** (`Counter`), and **Saturation** (`Gauge`) at every service boundary:

```python
from prometheus_client import Counter, Gauge, Histogram

REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds", "Request latency", ["method", "route", "status"],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10],
)
REQUEST_COUNT = Counter("http_requests_total", "Total HTTP requests", ["method", "route", "status"])
ERROR_COUNT = Counter("http_errors_total", "Total HTTP errors", ["method", "route", "error_type"])
DB_POOL_USAGE = Gauge("db_connection_pool_used", "Database connections in use")
```

**Strict cardinality rule**: Label values MUST be bounded (HTTP method, route template like `/users/{id}`, status code, user tier)—**never** raw URL paths (`/users/12345`), user IDs, request IDs, or unbounded error strings. Put high-cardinality IDs in structured logs or trace attributes instead.

## 4. OpenTelemetry Distributed Tracing

Check current [OpenTelemetry Python docs](https://opentelemetry.io/docs/languages/python/) for version-specific exporter options:

```python
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

def configure_tracing(service_name: str, otlp_endpoint: str) -> None:
    provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=otlp_endpoint)))
    trace.set_tracer_provider(provider)

tracer = trace.get_tracer(__name__)

def process_order(order_id: str) -> None:
    with tracer.start_as_current_span("process_order") as span:
        span.set_attribute("order.id", order_id)
        with tracer.start_as_current_span("charge_payment"):
            charge_payment(order_id)
```

## Checklist

- JSON structured logs with consistent fields and bound correlation IDs.
- Four Golden Signals instrumented at service boundaries with bounded labels and alerts.
- Correlation IDs / W3C traceparent propagated across async tasks and outbound HTTP calls.
- Never log secrets, PII, or credentials; test telemetry emission in integration tests.
