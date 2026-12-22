"""Deterministic acceptance cases; real timings run separately through the CLI in CI."""
from unittest.mock import Mock

import httpx
import pytest

from scripts import benchmark_dashboard as bench


def metadata(categories):
    return httpx.Response(200, request=httpx.Request("GET", "https://test.invalid/meta"),
                          json={"min_date":"2024-01-01", "max_date":"2025-12-09", "categories":categories})


def test_default_and_filtered_sales_are_distinct_verified_misses(monkeypatch):
    class Service:
        __slots__ = ()
        def build_payload(self):
            return object()

    service = Service()
    client = Mock()
    client.get.return_value = metadata(["Furniture", "Books", ""])
    keys = {}
    requests = []

    def timed(_client, params):
        key = tuple(sorted(params.items()))
        requests.append(key)
        if key not in keys:
            keys[key] = service.build_payload()
            return .25
        return .01

    monkeypatch.setattr(bench, "time_request", timed)
    original = Service.build_payload
    with bench.observe_builds(service) as builds:
        results = bench.run_cases(client, ["sales"], 1, 3, builds)
        assert builds() == 2
    assert Service.build_payload is original
    assert [r.name for r in results] == ["sales", "sales:category"]
    assert [(r.miss_seconds, r.hit_median_seconds, r.iterations) for r in results] == [(.25, .01, 3)] * 2
    assert len(requests) == 10 and len(set(requests)) == 2
    assert "categories" not in dict(requests[0]) and dict(requests[-1])["categories"] == "Books"


@pytest.mark.parametrize(("miss", "median", "expected"), [(.2, .01, 0), (2, .01, 1), (.2, 2, 1)])
def test_budget_cannot_be_hidden_by_warm_hits(miss, median, expected):
    row = bench.BenchmarkResult("sales:category", miss, median, median, 3)
    assert bench.report([row], 1.5) == expected


@pytest.mark.parametrize(("start_cached", "retain", "error"),
                         [(True, True, "first request"), (False, False, "repeated requests")])
def test_reject_prebuilt_and_repeatedly_recomputed_payloads(monkeypatch, start_cached, retain, error):
    cache, count = start_cached, 0
    def timed(_client, _params):
        nonlocal cache, count
        if not cache:
            count += 1
        cache = retain
        return .001
    monkeypatch.setattr(bench, "time_request", timed)
    with pytest.raises(RuntimeError, match=error):
        bench.benchmark_case(None, "sales", {}, 0, 2, lambda: count)


def test_reject_missing_filtered_case_and_non_success():
    client = Mock()
    client.get.return_value = metadata(["", " "])
    with pytest.raises(ValueError, match="No usable category"):
        bench.build_context(client)
    client.get.return_value = httpx.Response(503, request=httpx.Request("GET", "https://test.invalid/dashboard"))
    with pytest.raises(httpx.HTTPStatusError):
        bench.time_request(client, {"page": "sales"})


@pytest.mark.parametrize("argv", [
    ["--iterations", "0"], ["--warmup-runs", "-1"], ["--threshold-seconds", "nan"]
])
def test_invalid_sample_sizes_and_nan_budget_are_rejected(monkeypatch, argv):
    monkeypatch.setattr("sys.argv", ["benchmark_dashboard.py", *argv])
    with pytest.raises(SystemExit) as exc:
        bench.parse_args()
    assert exc.value.code == 2
