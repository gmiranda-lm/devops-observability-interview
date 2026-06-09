"""
Simple load generator so there's traffic to observe.

Usage:
    python loadgen.py                 # hits http://localhost:8000 forever
    BASE_URL=http://localhost:8000 python loadgen.py

Generates a realistic mix: lots of reads, some orders (a few of which fail
because book id 3 is out of stock), and periodic calls to the slow
/recommendations endpoint.
"""

import os
import random
import time

import requests

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")


def tick():
    roll = random.random()
    try:
        if roll < 0.45:
            requests.get(f"{BASE_URL}/books", timeout=5)
        elif roll < 0.75:
            book_id = random.choice([1, 2, 3, 4, 5, 99])  # 99 -> 404
            requests.get(f"{BASE_URL}/books/{book_id}", timeout=5)
        elif roll < 0.9:
            book_id = random.choice([1, 2, 3, 4, 5])  # id 3 -> 409 out of stock
            requests.post(
                f"{BASE_URL}/orders",
                json={"book_id": book_id, "quantity": random.randint(1, 4)},
                timeout=5,
            )
        else:
            requests.get(f"{BASE_URL}/recommendations", timeout=10)
    except requests.RequestException as exc:
        print(f"request failed: {exc}")


if __name__ == "__main__":
    print(f"Generating load against {BASE_URL} (Ctrl-C to stop)...")
    while True:
        tick()
        time.sleep(random.uniform(0.1, 0.4))
