from __future__ import annotations

import argparse
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
import os
import statistics
import sys
import time
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fastapi.testclient import TestClient

import nextgen_dashboard.backend.main as main_module


DEFAULT_PAGES = [
    "executive",
    "sales",
    "revenue",
    "marketing",
    "predictive",
    "customers",
    "retention",
    "products",
    "operations",
]


@dataclass
class BenchmarkResult:
    name: str
    miss_seconds: float
    hit_median_seconds: float
    hit_max_seconds: float
    iterations: int


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Benchmark NextGen dashboard API routes using FastAPI TestClient."
    )
    parser.add_argument(
        "--pages",
        nargs="+",
        default=DEFAULT_PAGES,
        choices=DEFAULT_PAGES,
        help="Dashboard pages to benchmark.",
    )
    parser.add_argument(
        "--warmup-runs",
        type=int,
        default=1,
        help="Number of warmup requests before timed iterations.",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=3,
        help="Number of timed iterations per route.",
    )
    parser.add_argument(
        "--threshold-seconds",
        type=float,
        default=None,
        help="Fail when a first payload miss or the median repeated hit exceeds this threshold.",
    )
    args = parser.parse_args()
    if args.iterations < 1 or args.warmup_runs < 0:
        parser.error("--iterations must be positive and --warmup-runs nonnegative")
    if args.threshold_seconds is not None and not (0 < args.threshold_seconds < float("inf")):
        parser.error("--threshold-seconds must be finite and positive")
    return args


def build_context(client: TestClient) -> tuple[dict[str, str], str]:
    response = client.get("/api/meta/filters")
    response.raise_for_status()
    payload = response.json()
    max_date = date.fromisoformat(payload["max_date"])
    min_date = date.fromisoformat(payload["min_date"])
    start_date = max(min_date, max_date - timedelta(days=365))
    # Select one real, deterministic category, never benchmark an empty/fabricated slice.
    categories = sorted(c for c in payload["categories"] if c and c.strip())
    if not categories:
        raise ValueError("No usable category in filter metadata; cannot benchmark filtered sales.")
    return {
        "start_date": start_date.isoformat(),
        "end_date": max_date.isoformat(),
    }, categories[0]


def page_params(page: str, base_context: dict[str, str]) -> dict[str, str]:
    params = {"page": page, **base_context}
    if page == "revenue":
        params["granularity"] = "Day"
    elif page == "predictive":
        params["scenario_mode"] = "Base"
    elif page != "retention":
        params["granularity"] = "Month"
    return params


def time_request(client: TestClient, params: dict[str, str]) -> float:
    started = time.perf_counter()
    response = client.get("/api/dashboard", params=params)
    elapsed = time.perf_counter() - started
    response.raise_for_status()
    return elapsed


@contextmanager
def observe_builds(service):
    """Count real payload builds without retaining their (potentially large) pandas inputs."""
    actual_build = type(service).build_payload
    count = 0

    def observed(instance, *args, **kwargs):
        nonlocal count
        if instance is service:
            count += 1
        return actual_build(instance, *args, **kwargs)

    with patch.object(type(service), "build_payload", new=observed):
        yield lambda: count


def benchmark_case(
    client: TestClient, name: str, params: dict[str, str], warmup_runs: int,
    iterations: int, builds: Callable[[], int],
) -> BenchmarkResult:
    before = builds()
    miss = time_request(client, params)
    if builds() != before + 1:
        raise RuntimeError(f"{name}: first request did not build exactly one fresh payload")

    for _ in range(warmup_runs):
        time_request(client, params)
    samples = [time_request(client, params) for _ in range(iterations)]
    if builds() != before + 1:
        raise RuntimeError(f"{name}: repeated requests rebuilt the payload instead of hitting cache")
    return BenchmarkResult(name, miss, statistics.median(samples), max(samples), iterations)


def run_cases(client, pages, warmups, iterations, builds):
    window, category = build_context(client)
    cases = [(page, page_params(page, window)) for page in dict.fromkeys(pages)]
    cases.append(("sales:category", {**page_params("sales", window), "categories": category}))
    print(f"Window: {window['start_date']} -> {window['end_date']}; sales category: {category}")
    return [benchmark_case(client, name, params, warmups, iterations, builds) for name, params in cases]


def report(results, threshold):
    print("First payload miss (after filter metadata); repeated hits on identical request.")
    print(f"{'case':<18} {'miss_s':>10} {'hit_med_s':>10} {'hit_max_s':>10} {'hits':>6}")
    failures = []
    for result in results:
        print(
            f"{result.name:<18} {result.miss_seconds:>10.4f} "
            f"{result.hit_median_seconds:>10.4f} {result.hit_max_seconds:>10.4f} "
            f"{result.iterations:>6}"
        )
        if threshold is not None:
            for label, seconds in (("miss", result.miss_seconds), ("hit median", result.hit_median_seconds)):
                if seconds > threshold:
                    failures.append(f"{result.name} {label}: {seconds:.4f}s > {threshold:.2f}s")
    if failures:
        print("Benchmark threshold exceeded: " + "; ".join(failures))
        return 1
    return 0


def main() -> int:
    args = parse_args()
    # This benchmark owns its TestClient process, not the running dashboard or its cache.
    with patch.dict(os.environ, {"NEXTGEN_SKIP_PREWARM": "1"}), TestClient(main_module.app) as client:
        with observe_builds(main_module.dashboard_service) as builds:
            results = run_cases(client, args.pages, args.warmup_runs, args.iterations, builds)
    return report(results, args.threshold_seconds)


if __name__ == "__main__":
    sys.exit(main())
