"""Release contract for the only warehouse projection intended for public Pages."""
import json
from decimal import Decimal
from pathlib import Path

import pytest

from scripts import export_public_account_health as exporter


def demo_rows():
    # Synthetic fixture regression, deliberately independent of the checked-in JSON.
    return [
        ("SignalWorks SaaS", 76, "watch", "billing_risk", Decimal("3100.00")),
        ("Metro Foods", 76, "watch", "support_risk", Decimal("840.00")),
        ("Urban Logistics", 88, "healthy", "support_risk", Decimal("0")),
        ("Blue Peak Health", 97, "healthy", "support_risk", Decimal("0")),
        ("Northstar Retail", 100, "healthy", "stable", Decimal("0")),
    ]


def test_published_shape_provenance_and_demonstrated_order():
    result = json.loads(exporter.SNAPSHOT.read_text(encoding="utf-8"))
    assert result == json.loads(exporter.render_snapshot(demo_rows()))
    assert len(exporter.SNAPSHOT.read_bytes()) < 20_000
    assert set(result) == {"accounts", "schema_version", "source"}
    assert result["source"] == {
        "kind": "synthetic_demo", "currency": "USD", "relation": "marts.mart_account_health",
        "inputs_sha256": exporter.inputs_fingerprint(exporter.ROOT),
    }
    assert all(set(row) == {"account_name", "health_score", "health_tier", "primary_risk_driver", "outstanding_amount"}
               for row in result["accounts"])


@pytest.mark.parametrize("bad", [
    ("unapproved-name", 76, "watch", "billing_risk", 10),
    ("Metro Foods", 101, "watch", "billing_risk", 10),
    ("Metro Foods", 76, "unapproved", "billing_risk", 10),
    ("Metro Foods", 76, "watch", "unapproved", 10),
    ("Metro Foods", 76, "watch", "billing_risk", Decimal("0.001")),
    ("Metro Foods", 76, "watch", "billing_risk", Decimal("NaN")),
    ("Metro Foods", 76, "watch", "billing_risk", 10, "extra-column"),
])
def test_unapproved_projection_refused(bad):
    with pytest.raises(ValueError):
        exporter.public_row(bad)


def test_missing_or_duplicate_identity_aborts():
    rows = demo_rows()
    for bad in (rows[:-1], rows + rows[:1], rows[:-1] + rows[:1]):
        with pytest.raises(ValueError):
            exporter.render_snapshot(bad)


def test_check_never_creates_or_repairs_snapshot(tmp_path: Path):
    target = tmp_path / "snapshot.json"
    for previous in (None, "stale\n"):
        if previous is not None:
            target.write_text(previous)
        with pytest.raises(ValueError, match="Missing or stale"):
            exporter.check_or_write("valid\n", write=False, path=target)
        assert (target.read_text() if target.exists() else None) == previous
    exporter.check_or_write("valid\n", write=True, path=target)
    exporter.check_or_write("valid\n", write=False, path=target)
    assert target.read_bytes() == b"valid\n"
