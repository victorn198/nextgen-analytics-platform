"""Calendar and grain boundaries for reported marketing and cohort values."""
import pandas as pd
import pytest

from nextgen_dashboard.backend.dashboard_service import DashboardService
from nextgen_dashboard.backend.retention_analytics import build_retention_snapshot
from nextgen_dashboard.backend.revenue import RevenueService


def test_cohort_as_of_date_admits_purchases_not_future_activity_or_credits():
    df = pd.DataFrame([
        ("prior", "2024-11-30", 2), ("prior", "2024-12-03", 2),
        ("a", "2024-12-04", 5), ("a", "2025-01-10", 6),
        ("b", "2024-12-11", 9), ("b", "2025-01-29", 9),
        ("new", "2025-01-13", 3), ("future", "2025-01-20", 9),
        ("credit_only", "2024-12-01", 0),
    ], columns=["customer_id", "order_day", "sales_amount"])
    df["order_day"] = pd.to_datetime(df["order_day"])
    start, mid, closed = map(pd.Timestamp, ("2024-12-01", "2025-01-15", "2025-01-31"))
    snap = build_retention_snapshot(df, start, mid)
    assert snap["cohort_sizes"].tolist() == [2, 1]
    assert snap["counts"].loc[start, 1] == 1
    assert snap["heatmap"].z_values[-1][:2] == [100.0, None]  # M1 is not closed.
    assert snap["eligible_counts"][1] == 0
    reported = DashboardService(RevenueService())._build_retention(df, start, mid)
    assert next(c for c in reported.cards if c.key == "retention_m1").formatted_value == "N/A"
    final = build_retention_snapshot(df, start, closed)
    assert final["cohort_sizes"].tolist() == [2, 2]
    assert final["retention"][1] == 100


def test_midmonth_start_does_not_relabel_older_customers_as_new():
    df = pd.DataFrame({"customer_id": ["old", "old", "new"], "order_day": pd.to_datetime(
        ["2025-01-04", "2025-01-18", "2025-01-20"])})
    snapshot = build_retention_snapshot(df, pd.Timestamp("2025-01-15"), pd.Timestamp("2025-01-31"))
    assert snapshot["cohort_sizes"].tolist() == [1]
    assert snapshot["latest_full_cohort_size"] == 0  # This selection began mid-month.


def test_marketing_cards_and_daily_curve_reconcile_for_overlapping_campaigns():
    campaigns = pd.DataFrame([
        ("base", "Base", "email", "London", "2025-01-01", "2025-01-31", 100, 40),
        ("also", "Also", "display", "London", "2025-01-11", "2025-01-20", 80, 20),
    ], columns=["campaign_id","campaign_name","channel","target_city","start_date","end_date","budget","spend"])
    sales = pd.DataFrame([
        ("p", "p", "a", "London", "2025-01-09", 10),
        ("a", "a", "a", "London", "2025-01-10", 20),
        ("b", "b", "a", "London", "2025-01-11", 60),
        ("c", "c", "b", "Paris", "2025-01-11", 900),
        ("d", "d", "c", "London", "2025-01-12", 0),
    ], columns=["order_line_id","order_id","customer_id","city","order_day","sales_amount"])
    sales["order_day"] = pd.to_datetime(sales["order_day"])
    payload = DashboardService(RevenueService())._build_marketing(
        sales, campaigns, pd.Timestamp("2025-01-10"), pd.Timestamp("2025-01-12"), "Day",
    )
    cards = {c.key: c.value for c in payload.cards}
    assert [t.current_value for t in payload.trend] == [20,60,0]
    assert [t.previous_value for t in payload.trend] == [10,20,60]
    assert sum(t.current_value for t in payload.trend) == cards["attributed_revenue"] == 80
    assert cards["marketing_spend"] == 60  # Full recorded spend, not an invented day rate.
    assert cards["marketing_roas"] == pytest.approx(80/60)
    assert any("full campaign" in s.lower() for s in payload.summary)


def test_new_customer_requires_purchase_in_slice_not_only_activity():
    from nextgen_dashboard.backend.dashboard_audit import _new_customers
    from nextgen_dashboard.backend.dashboard_service import _customer_new_counts
    frame = pd.DataFrame([
        ("return_first", "2025-01-01", 0), ("return_first", "2025-01-12", 10),
        ("credit_only", "2025-01-13", 0), ("other_city", "2025-01-12", 15),
        ("other_city", "2025-01-14", 0),
    ], columns=["customer_id", "order_day", "sales_amount"])
    frame["order_day"] = pd.to_datetime(frame["order_day"])
    selected = frame.iloc[[1, 2, 4]]
    for measure in (_customer_new_counts, _new_customers):
        assert measure(frame, selected, pd.Timestamp("2025-01-10"), pd.Timestamp("2025-01-15")) == 1


@pytest.mark.parametrize("n, cents_per_campaign", [(2, "50.01"), (3, "33.34")])
def test_odd_cent_allocations_reconcile_before_campaign_rounding(n, cents_per_campaign):
    campaigns = pd.DataFrame([
        {"campaign_id": str(i), "channel": "shared" if i < 2 else "other", "target_city": "London",
         "start_date": "2025-01-01", "end_date": "2025-01-31", "budget": 10, "spend": 10}
        for i in range(n)
    ])
    sales = pd.DataFrame({
        "order_line_id": ["prior", "line"], "order_id": ["old", "order"], "customer_id": ["a", "a"],
        "city": ["London", "London"], "order_day": pd.to_datetime(["2025-01-10", "2025-01-11"]),
        "sales_amount": [50.01, 100.01],
    })
    day = pd.Timestamp("2025-01-11")
    result = DashboardService(RevenueService())._build_marketing(sales, campaigns, day, day, "Day")
    cards = {c.key: c for c in result.cards}
    assert cards["attributed_revenue"].value == result.trend[0].current_value == 100.01
    assert cards["attributed_revenue"].previous_value == result.trend[0].previous_value == 50.01
    assert cards["marketing_roas"].value == pytest.approx(100.01 / (10*n))
    assert sum(p.current_value for p in result.secondary_chart.points) == pytest.approx(100.01)
    assert all(row.values["revenue"] == cents_per_campaign for row in result.detail_table.rows)
