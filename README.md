# Observability Interview — Bookstore API

Welcome! You've been handed a small but working web service, the **Bookstore API**.
It runs fine — but it's a black box. There are no metrics, no traces, and only
crude logging. If it got slow or started erroring in production, you'd be flying
blind.

**Your job:** make this service observable. You have ~45–60 minutes. Work through
the staged tasks below. It's fine if you don't finish every stage — we care more
about how you think than about completing a checklist.

You can talk through your decisions as you go. Ask us anything; we're happy to
point you at docs.

---

## What's already set up for you

A full local observability stack runs alongside the app via Docker Compose. **You
do not need to configure any of this** — it's wired up and waiting for the app to
emit telemetry.

| Service        | URL (forwarded port)        | Purpose                          |
| -------------- | --------------------------- | -------------------------------- |
| Bookstore API  | http://localhost:8000       | The service you're instrumenting |
| Prometheus     | http://localhost:9090       | Scrapes & stores metrics         |
| Grafana        | http://localhost:3000       | Dashboards & alerts (admin/admin)|
| Jaeger         | http://localhost:16686      | Distributed traces               |
| Loki           | http://localhost:3100       | Logs (queried via Grafana)       |
| OTel Collector | (internal)                  | Receives OTLP, fans out to above |

In Codespaces these appear under the **Ports** tab. Grafana already has
Prometheus, Jaeger, and Loki configured as data sources.

The app is pre-wired to send OTLP telemetry to the collector via these env vars
(already set in `docker-compose.yml`):

```
OTEL_SERVICE_NAME=bookstore-api
OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4317
```

The Python packages you'll likely want (`prometheus-client`, the OpenTelemetry
SDK + Flask instrumentation) are already in `app/requirements.txt`.

---

## Getting started

From the repo root:

```bash
# 1. Start everything
docker compose up --build

# 2. In a second terminal, confirm the app responds
curl localhost:8000/books

# 3. Generate some traffic to observe (leave this running)
python app/loadgen.py
```

After editing app code, rebuild just the app:

```bash
docker compose up -d --build app
```

Open **Prometheus → Status → Targets**. You'll see the `bookstore-api` target is
**DOWN** — that's expected until you complete Task 1.

---

## The app

A tiny Flask service in `app/`:

| Endpoint              | Method | Notes                                                       |
| --------------------- | ------ | ----------------------------------------------------------- |
| `/`                   | GET    | Service info                                                |
| `/books`              | GET    | List catalog (fast)                                         |
| `/books/<id>`         | GET    | Single book; **~15% of calls are slow**; unknown id → 404   |
| `/orders`             | POST   | Place an order; out-of-stock → 409 (book id 3 is sold out)  |
| `/recommendations`    | GET    | Calls a **consistently slow** downstream dependency         |

You'll mainly edit `app/app.py` and (optionally) `app/store.py`.

---

## Your tasks

### Task 1 — Expose metrics (~10 min)
Add a Prometheus-compatible `/metrics` endpoint to the app. At minimum, expose a
**request counter** and a **request latency histogram**, labelled by route,
method, and status code.

✅ Done when the `bookstore-api` target shows **UP** in Prometheus and you can
query your metrics there.

### Task 2 — Add distributed tracing (~15 min)
Instrument the app with OpenTelemetry so requests produce traces. Use the OTLP
exporter (endpoint is already configured). Auto-instrumentation for Flask is a
fine starting point; bonus points for a manual span around the slow downstream
call in `/recommendations`.

✅ Done when traces for your requests appear in **Jaeger** (search service
`bookstore-api`).

### Task 3 — Build a dashboard (~15 min)
In Grafana, build a dashboard for this service. Aim for the classic "RED" signals:
**Rate** (requests/sec), **Errors** (% non-2xx), and **Duration** (p50/p95
latency). Break down by route where it's useful.

✅ Done when you can show request rate, error rate, and a latency percentile on
one dashboard, populated by live traffic.

### Task 4 — Define an alert (~10 min)
Create one meaningful alert. For example: p95 latency above a threshold, or error
rate above ~5%. You can define it as a **Grafana alert** or as a **Prometheus
alerting rule** in `observability/prometheus/alert.rules.yml` (a commented example
is provided there). Explain *why* you chose that threshold.

✅ Done when the alert exists and you can articulate when it would fire.

### Stretch — Logs & the latency mystery
If you have time: send structured logs through to Loki and view them in Grafana.
Then use your new tooling to answer: **why is `/recommendations` slow, and how
would you fix it?** Your traces should make the answer visible.

---

## Tips

- You don't need to make all four signals perfect. A working metric + a clear
  explanation beats a half-built dashboard with no narrative.
- Think out loud about trade-offs: cardinality of labels, what you'd alert on in
  real life, metrics vs. traces vs. logs.
- If something in the stack misbehaves, tell us — debugging it together is fair game.

Good luck!
