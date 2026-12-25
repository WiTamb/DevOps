"""Generate demo traffic against TaskFlow API (feeds metrics, logs and traces).

Usage:
    python scripts/generate_traffic.py                       # 60 s against localhost:8000
    python scripts/generate_traffic.py --url http://localhost:8000 --duration 120

Only uses the Python standard library. Sends a realistic mix of successful
requests and expected client errors (404 and 422) so every dashboard panel moves.
"""

import argparse
import json
import random
import time
import urllib.error
import urllib.request


def call(base_url: str, method: str, path: str, body: dict | None = None) -> int:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(
        base_url + path, data=data, method=method, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:  # nosec B310
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--duration", type=int, default=60, help="seconds")
    parser.add_argument("--delay", type=float, default=0.1, help="pause between requests")
    args = parser.parse_args()

    counts: dict[int, int] = {}
    deadline = time.time() + args.duration
    print(f"Sending traffic to {args.url} for {args.duration}s ...")
    while time.time() < deadline:
        created = call(args.url, "POST", "/tasks", {"title": f"Task {random.randint(1, 999)}"})
        counts[created] = counts.get(created, 0) + 1
        task_id = random.randint(1, 50)
        for method, path, body in [
            ("GET", "/tasks", None),
            ("GET", f"/tasks/{task_id}", None),
            ("PUT", f"/tasks/{task_id}", {"title": "Updated", "completed": True}),
            ("GET", "/tasks/999999", None),           # expected 404
            ("POST", "/tasks", {"title": "   "}),      # expected 422
        ]:
            status = call(args.url, method, path, body)
            counts[status] = counts.get(status, 0) + 1
        if random.random() < 0.3:
            status = call(args.url, "DELETE", f"/tasks/{task_id}")
            counts[status] = counts.get(status, 0) + 1
        time.sleep(args.delay)
    print("Done. Responses by status code:", dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
