"""Local equivalent of mart_marketing_efficiency's eligible_sales contract."""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

import pandas as pd


LINE_COLUMNS = ["campaign_id", "order_line_id", "order_id", "customer_id", "order_day", "allocated_revenue"]


def eligible_campaign_sales(
    campaigns: pd.DataFrame, sales: pd.DataFrame, *, as_of=None
) -> pd.DataFrame:
    """Attribute a positive sales line once, split over all matching campaign windows."""
    if campaigns.empty or sales.empty:
        return pd.DataFrame(columns=LINE_COLUMNS)
    windows = campaigns[["campaign_id", "target_city", "start_date", "end_date"]].copy()
    windows["city_key"] = windows.pop("target_city").astype("string").str.lower()
    windows["start"] = pd.to_datetime(windows.pop("start_date"), errors="coerce").dt.normalize()
    today = pd.Timestamp(as_of if as_of is not None else pd.Timestamp.now()).normalize()
    windows["end"] = pd.to_datetime(windows.pop("end_date"), errors="coerce").dt.normalize().fillna(today)
    windows = windows.loc[windows["city_key"].notna() & windows["city_key"].ne("")]
    lines = sales.loc[sales["sales_amount"] > 0, ["order_line_id", "order_id", "customer_id", "order_day", "city", "sales_amount"]].copy()
    lines["city_key"] = lines.pop("city").astype("string").str.lower()
    lines["order_day"] = pd.to_datetime(lines["order_day"], errors="coerce").dt.normalize()
    matched = lines.merge(windows, on="city_key", how="inner")
    matched = matched.loc[matched["order_day"].between(matched["start"], matched["end"])].copy()
    if matched.empty:
        return pd.DataFrame(columns=LINE_COLUMNS)
    counts = matched.groupby("order_line_id", sort=False)["campaign_id"].transform("size")
    matched["allocated_revenue"] = matched["sales_amount"] / counts
    return matched[LINE_COLUMNS]


def _cents(value: float) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def attribute_campaigns(
    campaigns: pd.DataFrame, sales: pd.DataFrame, *, as_of=None, eligible: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Attach portfolio display metrics; preserve rows for campaigns without matches."""
    lines = eligible if eligible is not None else eligible_campaign_sales(campaigns, sales, as_of=as_of)
    result = campaigns.copy()
    groups = lines.groupby("campaign_id", sort=False)
    totals = groups["allocated_revenue"].sum()
    result["attributed_revenue"] = result["campaign_id"].map(totals).fillna(0.0).map(_cents)
    result["attributed_orders_count"] = result["campaign_id"].map(groups["order_id"].nunique()).fillna(0)
    result["attributed_customers_count"] = result["campaign_id"].map(groups["customer_id"].nunique()).fillna(0)
    spend = pd.to_numeric(result["spend"], errors="coerce").fillna(0.0)
    budget = pd.to_numeric(result["budget"], errors="coerce").fillna(0.0)
    def ratio(numerator, denominator):
        return numerator.div(denominator.where(denominator.ne(0))).fillna(0.0).map(_cents)
    result["roas"] = ratio(result["attributed_revenue"], spend)
    result["budget_utilization_pct"] = ratio(spend * 100.0, budget)
    result["acquisition_cost_proxy"] = ratio(spend, result["attributed_customers_count"])
    return result
