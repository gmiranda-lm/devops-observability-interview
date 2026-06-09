"""
In-memory data layer for the bookstore API.

Nothing here needs changing to complete the core tasks, but candidates are
welcome to instrument these functions too (e.g. spans around place_order and
the slow downstream call in get_recommendations).
"""

import random
import time

BOOKS = {
    1: {"id": 1, "title": "The Pragmatic Programmer", "price": 39.99, "stock": 8},
    2: {"id": 2, "title": "Site Reliability Engineering", "price": 34.99, "stock": 3},
    3: {"id": 3, "title": "Observability Engineering", "price": 45.00, "stock": 0},
    4: {"id": 4, "title": "The Phoenix Project", "price": 24.99, "stock": 12},
    5: {"id": 5, "title": "Designing Data-Intensive Applications", "price": 49.99, "stock": 5},
}


class InventoryError(Exception):
    """Raised when an order cannot be fulfilled."""


def place_order(book_id, quantity):
    book = BOOKS.get(book_id)
    if book is None:
        raise InventoryError(f"unknown book_id: {book_id}")

    # Simulate a write to a transactional store.
    time.sleep(random.uniform(0.05, 0.15))

    if book["stock"] < quantity:
        raise InventoryError(
            f"insufficient stock for '{book['title']}': "
            f"requested {quantity}, have {book['stock']}"
        )

    book["stock"] -= quantity
    return {
        "order_id": random.randint(10000, 99999),
        "book_id": book_id,
        "title": book["title"],
        "quantity": quantity,
        "total": round(book["price"] * quantity, 2),
    }


def get_recommendations():
    """
    Pretends to call a downstream recommendation service.

    NOTE FOR INTERVIEWERS: this is the planted performance problem. The call is
    consistently slow (~800ms-1.5s) because it makes three sequential round
    trips instead of one. A candidate with good tracing should be able to see
    the three serialized spans and explain how to fix it (parallelize / batch).
    """
    results = []
    for _ in range(3):
        # Each "round trip" to the downstream dependency.
        time.sleep(random.uniform(0.25, 0.5))
        results.append(random.choice(list(BOOKS.values()))["title"])
    return results
