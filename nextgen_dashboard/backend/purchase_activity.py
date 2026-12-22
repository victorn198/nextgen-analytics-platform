"""Shared purchase-event definition for customer acquisition and retention."""
from __future__ import annotations

import pandas as pd


def first_positive_purchase(frame: pd.DataFrame) -> pd.Series:
    """First observed positive net sale per customer, excluding credits/cancellations."""
    return frame.loc[frame["sales_amount"].gt(0)].groupby("customer_id")["order_day"].min()
