"""Prove the stakeholder guide's visible examples against real inputs and services."""
import csv
import json
from collections import Counter
from decimal import Decimal as D
from html.parser import HTMLParser
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

from fivetran_simulator.registered_sources import profile_rows
from nextgen_dashboard.backend import main
from nextgen_dashboard.backend.data_source import DashboardSettings
from nextgen_dashboard.backend.predictive_analytics import fit_holt_linear
from nextgen_dashboard.backend.source_health import SourceHealthService
from scripts.build_public_tour import APPROVED_FILES

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "public-demo/business-rules.html"


class Guide(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links, self.samples, self.key = set(), [], {}, None
        self.feed(RULES.read_text())

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "a":
            self.links.append(a["href"])
        if tag == "output":
            self.key = a["data-check"]
            self.samples[self.key] = ""

    def handle_data(self, text):
        if self.key:
            self.samples[self.key] += text

    def handle_endtag(self, tag):
        if tag == "output":
            self.key = None


def test_full_local_app_and_tour_share_one_rulebook():
    guide = Guide()
    views = {"sales-overview", "account-health", "source-health", "predictive-outlook"}
    assert views <= guide.ids
    assert {f"#{v}" for v in views} <= set(guide.links)
    assert "public-demo/business-rules.html" in APPROVED_FILES
    assert 'href="business-rules.html#account-health"' in (ROOT / "public-demo/index.html").read_text()
    with TestClient(main.app) as client:
        assert 'href="/business-rules"' in client.get("/").text
        response = client.get("/business-rules")
        assert response.status_code == 200 and response.content == RULES.read_bytes()


def test_sales_example_matches_full_canonical_source():
    s = Guide().samples
    gross = credits = units = D(0)
    orders = set()
    with (ROOT / "data/canonical/online_retail_uci_sample.csv").open() as f:
        for row in csv.DictReader(f):
            qty, price = D(row["Quantity"]), D(row["UnitPrice"])
            if not all(row[k] for k in ("InvoiceNo", "StockCode", "Description", "CustomerID", "InvoiceDate")) or price <= 0 or qty == 0:
                continue
            value = abs(qty) * price.quantize(D(".01"))
            gross += value
            units += abs(qty)
            if row["InvoiceNo"].upper().startswith("C") or qty < 0:
                credits += value
            orders.add(row["InvoiceNo"])
    net = gross - credits
    assert [s[k] for k in ("gross", "credits", "net", "orders", "ticket", "cancel-rate", "items-per-order")] == [
        f"{gross:,.2f}", f"{credits:,.2f}", f"{net:,.2f}", f"{len(orders):,}", f"{net/len(orders):,.2f}", f"{100*credits/gross:.2f}%", f"{units/len(orders):.2f}"
    ]


def test_account_example_matches_reviewed_snapshot():
    s = Guide().samples
    rows = json.loads((ROOT / "public-demo/data/account-health.json").read_text())["accounts"]
    tiers = Counter(r["health_tier"] for r in rows)
    assert [s[k] for k in ("healthy", "watch", "risk", "balance", "mean-score")] == [
        str(tiers["healthy"]), str(tiers["watch"]), str(tiers["risk"]), f"{sum(r['outstanding_amount'] for r in rows):,.0f}",
        f"{sum(r['health_score'] for r in rows)/len(rows):.1f}"]


def test_support_and_short_history_examples_match_production_functions():
    s = Guide().samples
    rows = json.loads((ROOT / "data/sources/support_tickets.json").read_text())
    profile = profile_rows(rows, "ticket_id", tuple(rows[0]))
    assert [s[k] for k in ("support-rows", "duplicate-keys", "missing-cells")] == [
        str(profile.row_count), str(profile.duplicate_key_count), str(sum(profile.null_counts.values()))]
    sample = pd.Series([100., 110.], index=pd.date_range("2025-01-01", periods=2, freq="MS"))
    fit = fit_holt_linear(sample, horizon=3)
    assert s["forecast"] == ", ".join(str(int(v)) for v in fit.forecast)
    assert fit.forecast.equals(fit.lower) and fit.lower.equals(fit.upper)


def test_retired_source_cannot_inflate_registered_null_card_or_detail(monkeypatch):
    monkeypatch.setenv("DASHBOARD_SOURCE_MODE", "database")
    svc = SourceHealthService(DashboardSettings.from_env())
    monkeypatch.setattr(svc, "_load_registry_index", lambda: {"registered": {}})
    monkeypatch.setattr(svc, "_latest_loads", lambda: [])
    def row(source, count):
        return {"source_name": source, "column_name": "key", "metric_name": "null_count", "metric_value": count}
    monkeypatch.setattr(svc, "_profile_rows", lambda: [row("registered", 2), row("retired", 99)])
    payload = svc.build_payload()
    assert next(card.value for card in payload.cards if card.key == "null_values") == "2"
    assert all("retired" not in str(r.values) for r in payload.profile_table.rows)
