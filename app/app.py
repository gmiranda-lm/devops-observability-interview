"""
Bookstore API — a small Flask service for the observability interview.

This service WORKS but is BLIND: there are no metrics, no traces, and only
basic print-style logging. Your job is to make it observable. See the README
for the staged tasks.

Endpoints:
    GET  /                 health/info
    GET  /books            list all books
    GET  /books/<id>       fetch a single book (has variable latency)
    POST /orders           place an order (can fail / is slow under load)
    GET  /recommendations  "expensive" call that fans out to a slow dependency

Run locally:
    pip install -r requirements.txt
    flask --app app run --port 8000
"""

import json
import logging
import os
import random
import time

from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from opentelemetry import trace
from opentelemetry._logs import set_logger_provider
from opentelemetry.exporter.otlp.proto.grpc._log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from store import BOOKS, place_order, get_recommendations, InventoryError

app = Flask(__name__)

SERVICE_NAME = os.getenv("OTEL_SERVICE_NAME", "bookstore-api")

resource = Resource.create({"service.name": SERVICE_NAME})

trace_provider = TracerProvider(resource=resource)
trace_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
trace.set_tracer_provider(trace_provider)
FlaskInstrumentor().instrument_app(app, excluded_urls="/metrics")
tracer = trace.get_tracer(__name__)

logger_provider = LoggerProvider(resource=resource)
logger_provider.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter()))
set_logger_provider(logger_provider)

otel_log_handler = LoggingHandler(level=logging.INFO, logger_provider=logger_provider)
app.logger.addHandler(otel_log_handler)
app.logger.setLevel(logging.INFO)

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests handled by the Bookstore API.",
    ["route", "method", "status"],
)

REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds for the Bookstore API.",
    ["route", "method", "status"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.5, 5.0),
)


def route_template():
    if request.url_rule is None:
        return "unknown"
    return request.url_rule.rule


@app.before_request
def start_request_timer():
    g.request_start_time = time.perf_counter()


@app.after_request
def record_request_telemetry(response):
    if request.endpoint == "metrics":
        return response

    duration = time.perf_counter() - g.get("request_start_time", time.perf_counter())
    labels = {
        "route": route_template(),
        "method": request.method,
        "status": str(response.status_code),
    }
    REQUEST_COUNT.labels(**labels).inc()
    REQUEST_LATENCY.labels(**labels).observe(duration)

    span = trace.get_current_span()
    span_context = span.get_span_context()
    app.logger.info(
        json.dumps(
            {
                "event": "request_completed",
                "route": labels["route"],
                "method": labels["method"],
                "status": labels["status"],
                "duration_seconds": round(duration, 6),
                "trace_id": format(span_context.trace_id, "032x"),
                "span_id": format(span_context.span_id, "016x"),
            }
        ),
        extra={
            "event": "request_completed",
            "http_route": labels["route"],
            "http_method": labels["method"],
            "http_status_code": response.status_code,
            "duration_seconds": duration,
        },
    )

    return response


@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


@app.route("/")
def index():
    return jsonify(
        {
            "service": "bookstore-api",
            "status": "ok",
            "endpoints": ["/books", "/books/<id>", "/orders", "/recommendations"],
        }
    )


@app.route("/books")
def list_books():
    # Cheap endpoint: returns the in-memory catalog.
    return jsonify(list(BOOKS.values()))


@app.route("/books/<int:book_id>")
def get_book(book_id):
    # This endpoint has variable latency: a small fraction of lookups are slow.
    # (Simulates a cold cache / occasional slow read.)
    if random.random() < 0.15:
        time.sleep(random.uniform(0.4, 1.2))

    book = BOOKS.get(book_id)
    if book is None:
        return jsonify({"error": "book not found", "id": book_id}), 404
    return jsonify(book)


@app.route("/orders", methods=["POST"])
def create_order():
    payload = request.get_json(silent=True) or {}
    book_id = payload.get("book_id")
    quantity = payload.get("quantity", 1)

    if book_id is None:
        return jsonify({"error": "book_id is required"}), 400

    try:
        order = place_order(book_id, quantity)
    except InventoryError as exc:
        # Business error: out of stock or unknown book.
        return jsonify({"error": str(exc)}), 409

    return jsonify(order), 201


@app.route("/recommendations")
def recommendations():
    # Fans out to a "downstream service" that is consistently slow.
    # This is the endpoint hiding the latency problem in the debug scenario.
    start = time.perf_counter()
    with tracer.start_as_current_span("recommendations.downstream") as span:
        span.set_attribute("peer.service", "recommendation-service")
        span.set_attribute("downstream.call_count", 3)
        recs = get_recommendations()
        duration = time.perf_counter() - start
        span.set_attribute("recommendations.count", len(recs))
        span.set_attribute("downstream.duration_seconds", duration)

    app.logger.info(
        json.dumps(
            {
                "event": "downstream_call_completed",
                "route": "/recommendations",
                "dependency": "recommendation-service",
                "duration_seconds": round(duration, 6),
                "recommendations_count": len(recs),
            }
        ),
        extra={
            "event": "downstream_call_completed",
            "http_route": "/recommendations",
            "dependency": "recommendation-service",
            "duration_seconds": duration,
            "recommendations_count": len(recs),
        },
    )
    return jsonify({"recommendations": recs})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
