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

import random
import time

from flask import Flask, jsonify, request

from store import BOOKS, place_order, get_recommendations, InventoryError

app = Flask(__name__)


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
    recs = get_recommendations()
    return jsonify({"recommendations": recs})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
