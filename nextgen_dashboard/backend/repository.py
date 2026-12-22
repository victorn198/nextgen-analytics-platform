from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from threading import RLock
from time import monotonic
import os

import pandas as pd
from sqlalchemy.exc import SQLAlchemyError

from .marketing_attribution import attribute_campaigns
from .purchase_activity import first_positive_purchase

from .data_source import (
    DashboardDataSource,
    DashboardSettings,
    DataSourceError,
    MissingLocalRelation,
)


@dataclass(slots=True)
class RepositoryHealth:
    status: str
    message: str


class InvalidDateRange(ValueError):
    """A request bound is invalid, rather than the source being unavailable."""


@dataclass(frozen=True, slots=True)
class SalesSnapshot:
    frame: pd.DataFrame
    metadata: dict[str, object]
    first_purchase: pd.Series
    revision: int


_READ_ERRORS = (OSError, ValueError, KeyError, ImportError, SQLAlchemyError)


class SalesRepository:
    def __init__(self, *, ttl_seconds: int | None = None, clock=monotonic) -> None:
        self.settings = DashboardSettings.from_env()
        self.data_source = DashboardDataSource(self.settings)
        self._ttl = max(0, ttl_seconds if ttl_seconds is not None else int(os.getenv("NEXTGEN_CACHE_TTL_SECONDS", "300")))
        self._clock = clock
        self._lock = RLock()
        self._snapshot: SalesSnapshot | None = None
        self._expires_at = 0.0

    def health(self) -> RepositoryHealth:
        try:
            self.snapshot()
        except DataSourceError:
            return RepositoryHealth(status="error", message="Required sales data is unavailable.")
        return RepositoryHealth(status="ok", message="Required sales data is ready.")

    def snapshot(self, force_refresh: bool = False) -> SalesSnapshot:
        """Read one coherent generation, including all derived filter/cohort data."""
        with self._lock:
            if self._snapshot is not None and not force_refresh and self._clock() < self._expires_at:
                return self._snapshot
            try:
                frame = self._read_sales_frame()
                if frame.empty:
                    raise DataSourceError("No dated sales rows are available.")
                metadata = self._metadata_for(frame)
                purchases = first_positive_purchase(frame)
            except _READ_ERRORS as exc:
                raise DataSourceError("Required sales tables could not be loaded.") from exc
            revision = self._snapshot.revision + 1 if self._snapshot is not None else 1
            self._snapshot = SalesSnapshot(frame, metadata, purchases, revision)
            self._expires_at = self._clock() + self._ttl
            return self._snapshot

    def load_sales_model(self, force_refresh: bool = False) -> pd.DataFrame:
        return self.snapshot(force_refresh).frame

    def _read_sales_frame(self) -> pd.DataFrame:
        sales_df = self.data_source.load_sales_model()
        sales_df.columns = [col.lower() for col in sales_df.columns]
        sales_df["order_date"] = pd.to_datetime(sales_df["order_date"], errors="coerce")
        sales_df = sales_df.dropna(subset=["order_date"]).copy()
        sales_df["order_date"] = sales_df["order_date"].dt.tz_localize(None)
        sales_df["order_day"] = sales_df["order_date"].dt.normalize()

        for numeric_col in ("sales_amount", "quantity", "unit_price"):
            if numeric_col in sales_df.columns:
                sales_df[numeric_col] = pd.to_numeric(
                    sales_df[numeric_col], errors="coerce"
                ).fillna(0.0)

        if "gross_sales_amount" not in sales_df.columns:
            sales_df["gross_sales_amount"] = sales_df["sales_amount"]
        else:
            sales_df["gross_sales_amount"] = pd.to_numeric(
                sales_df["gross_sales_amount"], errors="coerce"
            ).fillna(0.0)

        if "cancelled_sales_amount" not in sales_df.columns:
            if "status" in sales_df.columns:
                cancelled_mask = sales_df["status"].astype(str).str.lower() == "cancelled"
                sales_df["cancelled_sales_amount"] = sales_df["gross_sales_amount"].where(
                    cancelled_mask,
                    0.0,
                )
                sales_df["sales_amount"] = sales_df["gross_sales_amount"].where(
                    ~cancelled_mask,
                    0.0,
                )
            else:
                sales_df["cancelled_sales_amount"] = 0.0
        else:
            sales_df["cancelled_sales_amount"] = pd.to_numeric(
                sales_df["cancelled_sales_amount"], errors="coerce"
            ).fillna(0.0)

        if "is_cancelled" not in sales_df.columns:
            sales_df["is_cancelled"] = (
                sales_df["status"].astype(str).str.lower() == "cancelled"
                if "status" in sales_df.columns
                else False
            )

        return sales_df

    def load_marketing_model(self, *, snapshot: SalesSnapshot | None = None) -> pd.DataFrame:
        try:
            frame = self.data_source.read_relation("marts", "mart_marketing_efficiency")
        except MissingLocalRelation:
            if self.settings.data_source_mode != "local":
                raise
            try:
                return self._marketing_from_fixture(snapshot or self.snapshot())
            except _READ_ERRORS as exc:
                raise DataSourceError("Local marketing data could not be loaded.") from exc
        except _READ_ERRORS as exc:
            raise DataSourceError("Marketing data could not be loaded.") from exc
        frame.columns = [col.lower() for col in frame.columns]
        return _normalize_marketing_frame(frame)

    def _marketing_from_fixture(self, snapshot: SalesSnapshot) -> pd.DataFrame:
        path = Path(__file__).resolve().parents[2] / "data" / "sources" / "marketing_campaigns.csv"
        raw = pd.read_csv(path)
        raw.columns = [col.lower() for col in raw.columns]
        campaigns = _normalize_marketing_frame(raw)
        return _normalize_marketing_frame(attribute_campaigns(campaigns, snapshot.frame))

    def filter_frame_by_date(
        self,
        frame: pd.DataFrame,
        start_date: pd.Timestamp | None,
        end_date: pd.Timestamp | None,
    ) -> pd.DataFrame:
        scoped = frame
        if start_date is not None:
            scoped = scoped[
                scoped["order_day"] >= pd.Timestamp(start_date).normalize()
            ]
        if end_date is not None:
            scoped = scoped[
                scoped["order_day"] <= pd.Timestamp(end_date).normalize()
            ]
        return scoped

    def filter_sales(
        self,
        start_date: pd.Timestamp | None,
        end_date: pd.Timestamp | None,
        categories: list[str] | None,
        cities: list[str] | None,
        *, snapshot: SalesSnapshot | None = None,
    ) -> pd.DataFrame:
        scoped = (snapshot or self.snapshot()).frame

        if categories:
            scoped = scoped[scoped["category"].isin(categories)]
        if cities:
            scoped = scoped[scoped["city"].isin(cities)]

        return self.filter_frame_by_date(scoped, start_date, end_date)

    def customer_first_purchase(self) -> pd.Series:
        return self.snapshot().first_purchase

    def filter_metadata(self) -> dict[str, object]:
        return dict(self.snapshot().metadata)

    @staticmethod
    def _metadata_for(sales_df: pd.DataFrame) -> dict[str, object]:
        min_ts = sales_df["order_day"].min()
        max_ts = sales_df["order_day"].max()
        max_date = max_ts.date()

        default_start = (max_ts - pd.Timedelta(days=365)).date()
        if default_start < min_ts.date():
            default_start = min_ts.date()

        categories = (
            sorted(sales_df["category"].dropna().astype(str).unique().tolist())
            if "category" in sales_df.columns
            else []
        )
        cities = (
            sorted(sales_df["city"].dropna().astype(str).unique().tolist())
            if "city" in sales_df.columns
            else []
        )

        return {
            "min_date": min_ts.date().isoformat(),
            "max_date": max_date.isoformat(),
            "default_start_date": default_start.isoformat(),
            "default_end_date": max_date.isoformat(),
            "categories": categories,
            "cities": cities,
        }

    def validate_date_range(
        self, start: date | None, end: date | None, *, snapshot: SalesSnapshot | None = None
    ) -> tuple[pd.Timestamp, pd.Timestamp]:
        meta = (snapshot or self.snapshot()).metadata
        min_date = pd.Timestamp(meta["min_date"])
        max_date = pd.Timestamp(meta["max_date"])
        start_ts = pd.Timestamp(start) if start is not None else min_date
        end_ts = pd.Timestamp(end) if end is not None else max_date

        if start_ts < min_date:
            start_ts = min_date
        if end_ts > max_date:
            end_ts = max_date
        if start_ts > end_ts:
            raise InvalidDateRange("start_date must be less than or equal to end_date.")

        return start_ts.normalize(), end_ts.normalize()


def _normalize_marketing_frame(frame: pd.DataFrame) -> pd.DataFrame:
    expected_columns = [
        "campaign_id",
        "campaign_name",
        "channel",
        "start_date",
        "end_date",
        "target_city",
        "status",
        "budget",
        "spend",
        "attributed_orders_count",
        "attributed_customers_count",
        "attributed_revenue",
        "roas",
        "budget_utilization_pct",
        "acquisition_cost_proxy",
    ]
    if frame.empty:
        return pd.DataFrame(columns=expected_columns)

    frame = frame.copy()
    for column in ("start_date", "end_date"):
        if column in frame.columns:
            frame[column] = pd.to_datetime(frame[column], errors="coerce").dt.normalize()
        else:
            frame[column] = pd.NaT
    for column in (
        "budget",
        "spend",
        "attributed_orders_count",
        "attributed_customers_count",
        "attributed_revenue",
        "roas",
        "budget_utilization_pct",
        "acquisition_cost_proxy",
    ):
        if column not in frame.columns:
            frame[column] = 0.0
        frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0.0)
    for column in ("campaign_id", "campaign_name", "channel", "target_city", "status"):
        if column not in frame.columns:
            frame[column] = ""
        frame[column] = frame[column].fillna("").astype(str)
    return frame
