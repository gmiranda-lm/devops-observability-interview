# Interviewer Guide — Observability Interview

**Audience: interviewers only. Do not share with the candidate.**

This is a 45–60 minute hands-on exercise. The candidate is given a working but
un-instrumented Flask service plus a fully wired observability stack (Prometheus,
Grafana, OpenTelemetry Collector, Jaeger, Loki). They make it observable.

The point is to watch *how they reason*, not whether they finish. A strong
candidate may not complete Task 4; a weak one may complete all four by pattern-
matching without understanding. Probe with "why".

---

## Before the interview

1. Push this repo to GitHub (see "Pushing to GitHub" in the chat / below).
2. Create a Codespace from the repo and run `docker compose up --build` once to
   warm the image cache and confirm the stack is healthy on your machine.
3. Either give the candidate their own Codespace from the repo, or use a shared
   live-share session so you can watch. Have the candidate share their screen.
4. Start `python app/loadgen.py` so there's traffic to look at (or let them do it
   as part of getting oriented — seeing them generate load is itself signal).

The candidate sees only `README.md`. Keep this guide and `SCORING_RUBRIC.md`
private (e.g. delete them from the candidate's copy, or keep the candidate on a
branch that doesn't include them).

---

## What "good" looks like, task by task

### Task 1 — Metrics endpoint

Expected approach: `prometheus-client`, exposing `/metrics`, with a Counter and a
Histogram labelled by method/route/status. A clean reference implementation:

```python
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from flask import Response, request
import time

REQUESTS = Counter(
    "http_requests_total", "Total HTTP requests",
    ["method", "route", "status"],
)
LATENCY = Histogram(
    "http_request_duration_seconds", "Request latency",
    ["method", "route"],
)

@app.before_request
def _start_timer():
    request._start = time.perf_counter()

@app.after_request
def _record(response):
    route = request.url_rule.rule if request.url_rule else "unmatched"
    REQUESTS.labels(request.method, route, response.status_code).inc()
    LATENCY.labels(request.method, route).observe(time.perf_counter() - request._start)
    return response

@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)
```

Good signals:
- Uses `request.url_rule.rule` (the template, e.g. `/books/<int:book_id>`) rather
  than `request.path` — shows they understand **label cardinality** (raw paths
  would explode the series count with one per book id).
- Histogram for latency, not a gauge or summary-by-hand.
- Knows the target will flip to UP in Prometheus and verifies it.

Red flags: per-request unique labels, no latency metric, hard-codes a single
counter with no labels, or can't explain what a histogram bucket is.

### Task 2 — Tracing

Expected approach: OpenTelemetry SDK + `FlaskInstrumentor`, OTLP exporter (the
endpoint is pre-set via env). Reference:

```python
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor

trace.set_tracer_provider(TracerProvider(resource=Resource.create()))
trace.get_tracer_provider().add_span_processor(
    BatchSpanProcessor(OTLPSpanExporter())  # reads OTEL_EXPORTER_OTLP_ENDPOINT
)
FlaskInstrumentor().instrument_app(app)
```

Bonus: a manual child span around the slow downstream loop in
`store.get_recommendations()`:

```python
tracer = trace.get_tracer(__name__)
def get_recommendations():
    results = []
    for i in range(3):
        with tracer.start_as_current_span(f"downstream.fetch.{i}"):
            time.sleep(...)
            ...
```

Good signals: traces show up in Jaeger; understands the trace → span → context
model; knows auto-instrumentation gives a span per request "for free"; recognises
`BatchSpanProcessor` vs `SimpleSpanProcessor` trade-off.

Red flags: confuses traces with logs, doesn't know what a span is, can't navigate
Jaeger to find their service.

### Task 3 — Dashboard (RED method)

Reference PromQL the candidate should land near:

- **Rate:** `sum(rate(http_requests_total[1m])) by (route)`
- **Errors:** `sum(rate(http_requests_total{status=~"4..|5.."}[1m])) / sum(rate(http_requests_total[1m]))`
- **Duration (p95):** `histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le, route))`

Good signals: reaches for RED/USE methodology unprompted; uses `rate()` on
counters (doesn't graph raw counter values); uses `histogram_quantile` correctly;
breaks down by route to spot that `/recommendations` and the slow `/books/<id>`
tail dominate latency.

Red flags: graphs the raw counter, picks p50 only and calls it done, no error
panel, can't explain why `rate()` is needed.

A ready-to-import reference dashboard JSON is at the bottom of this file.

### Task 4 — Alerting

Either a Grafana alert or a Prometheus rule (see
`observability/prometheus/alert.rules.yml`). Content matters more than location.

Good signals: picks a threshold and **justifies it** (e.g. "p95 > 750ms because
the slow `/books/<id>` tail is ~1.2s and I want to catch sustained degradation,
with a `for: 2m` to avoid flapping"); knows about `for:` duration to suppress
noise; distinguishes symptom-based (latency/errors, user-facing) from
cause-based alerts and prefers symptom-based.

Red flags: alerts on a raw counter, no `for:` clause, threshold pulled from thin
air with no reasoning, alerts on something that would page constantly.

### Stretch — Logs + the latency mystery

The planted issue: `store.get_recommendations()` makes **three sequential**
round trips (~250–500ms each) instead of one batched/parallel call, so
`/recommendations` is reliably ~0.8–1.5s. With tracing in place (especially the
manual child spans), the candidate should see three serialized spans stacked end
to end and conclude: parallelize the calls (threads/async) or batch into one
request. A great candidate connects the trace waterfall to the fix without
guessing.

Logs: structured JSON logs shipped via OTLP to Loki, viewable in Grafana's
Explore (`{service_name="bookstore-api"}`). Treat as a bonus.

---

## Conversation prompts (use throughout)

- "What's the difference between metrics, logs, and traces — when do you reach for each?"
- "You labelled by route. What happens if you'd labelled by full path instead?"
- "This dashboard looks healthy. How would you know if it weren't?"
- "Would this alert have paged you for the `/recommendations` problem? Should it?"
- "If this were 50 services instead of 1, what changes about your approach?"
- "What's the cost of all this telemetry — cardinality, sampling, retention?"

---

## Common pitfalls / how to unstick

- **App won't rebuild after edits:** `docker compose up -d --build app`.
- **Prometheus target DOWN:** expected before Task 1; after, check `/metrics`
  returns text at `localhost:8000/metrics`.
- **No traces in Jaeger:** ensure `BatchSpanProcessor` flushed (give it ~10s and
  some traffic); confirm `OTEL_EXPORTER_OTLP_ENDPOINT` is set (it is, in compose).
- **Loki rejects logs:** version-sensitive; if it misbehaves, treat logs as
  optional and don't penalise.
- It's fine to give hints. Note in scoring how much help was needed.

---

## Reference dashboard JSON

Drop this into `observability/grafana/dashboards/files/red.json` and restart
Grafana to have a model dashboard available (don't show it to the candidate
before they attempt Task 3). It assumes the metric names from the Task 1 reference.

```json
{
  "title": "Bookstore API — RED",
  "schemaVersion": 39,
  "panels": [
    {
      "type": "timeseries", "title": "Request rate (req/s) by route",
      "gridPos": {"h": 8, "w": 12, "x": 0, "y": 0},
      "targets": [{"expr": "sum(rate(http_requests_total[1m])) by (route)", "legendFormat": "{{route}}"}]
    },
    {
      "type": "timeseries", "title": "Error ratio (4xx+5xx)",
      "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0},
      "targets": [{"expr": "sum(rate(http_requests_total{status=~\"4..|5..\"}[1m])) / sum(rate(http_requests_total[1m]))"}]
    },
    {
      "type": "timeseries", "title": "Latency p95 by route",
      "gridPos": {"h": 8, "w": 24, "x": 0, "y": 8},
      "targets": [{"expr": "histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le, route))", "legendFormat": "{{route}}"}]
    }
  ]
}
```
