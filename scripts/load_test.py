"""
Lightweight zero-dependency load/smoke test script for staging or local verification.

Usage:
    python scripts/load_test.py --base-url https://productivity-backend.onrender.com --requests 50 --workers 10
"""

import argparse
import concurrent.futures
import statistics
import time
import urllib.error
import urllib.request


def probe(url: str, timeout: float) -> tuple[int, float]:
    start = time.monotonic()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            resp.read()
            return resp.status, (time.monotonic() - start) * 1000
    except urllib.error.HTTPError as e:
        return e.code, (time.monotonic() - start) * 1000
    except Exception:
        return 0, (time.monotonic() - start) * 1000


def main():
    parser = argparse.ArgumentParser(description="Productivy health endpoint load tester")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000", help="API base URL")
    parser.add_argument("--path", default="/api/health/", help="Endpoint path to test")
    parser.add_argument("--requests", type=int, default=40, help="Total requests")
    parser.add_argument("--workers", type=int, default=8, help="Concurrent workers")
    parser.add_argument("--timeout", type=float, default=10.0, help="Per-request timeout (s)")
    args = parser.parse_args()

    url = args.base_url.rstrip("/") + args.path
    latencies = []
    errors = 0

    wall_start = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(lambda _: probe(url, args.timeout), range(args.requests)))
    wall_s = time.monotonic() - wall_start

    for code, ms in results:
        latencies.append(ms)
        if code != 200:
            errors += 1

    latencies.sort()
    p50 = statistics.median(latencies)
    p95_idx = min(len(latencies) - 1, int(len(latencies) * 0.95))
    p95 = latencies[p95_idx]

    print(f"URL: {url}")
    print(f"Requests: {args.requests} | Workers: {args.workers} | Total time: {wall_s:.2f}s | RPS: {args.requests / max(wall_s, 0.001):.1f}")
    print(f"Errors: {errors} ({100 * errors / max(args.requests, 1):.1f}%)")
    print(f"Latency: p50={p50:.1f}ms | p95={p95:.1f}ms | max={max(latencies):.1f}ms")


if __name__ == "__main__":
    main()
