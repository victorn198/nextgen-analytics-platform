"""Publish or verify the small synthetic Account Health projection for GitHub Pages."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from contextlib import closing
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "public-demo/data/account-health.json"
# Publication allowlist, not a metric definition. New fixture accounts require review.
PUBLIC_ACCOUNTS = {
    "ACC_001": "Northstar Retail", "ACC_002": "Metro Foods",
    "ACC_003": "Urban Logistics", "ACC_004": "Blue Peak Health",
    "ACC_005": "SignalWorks SaaS",
}
FIELDS = ("account_name", "health_score", "health_tier", "primary_risk_driver", "outstanding_amount")
DRIVERS = {"billing_risk", "support_risk", "commercial_follow_up", "stable"}
# Never fetch a name from an unknown account, an individual owner, or source records.
# Any extra/missing row, renamed account, or duplicate identity stops publication.
QUERY = """
SELECT account_name, health_score, health_tier, primary_risk_driver, outstanding_amount
FROM marts.mart_account_health
WHERE (account_id, account_name) IN (
  SELECT * FROM unnest(%s::text[], %s::text[])
) AND (SELECT count(*) FROM marts.mart_account_health) = %s
ORDER BY health_score ASC, outstanding_amount DESC, open_ticket_count DESC, account_id ASC
"""


def inputs_fingerprint(root: Path) -> str:
    """Identify the fixture records and SQL rules used by the five exported fields."""
    paths = [
        root / "dbtproject/models/marts/mart_account_health.sql",
        root / "data/sources/support_tickets.json",
        root / "fivetran_simulator/source_registry.yml",
    ]
    for name in ("crm_accounts", "billing_invoices", "support_tickets"):
        paths.append(root / f"dbtproject/models/staging/stg_{name}.sql")
    for directory in ("crm_api", "billing_api"):
        paths.extend((root / "data/sources" / directory).glob("*.json"))
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(path.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return digest.hexdigest()


def public_amount(value):
    amount = Decimal(str(value))
    if not amount.is_finite() or amount < 0 or amount != amount.quantize(Decimal("0.01")):
        raise ValueError("Invalid USD amount in demo mart")
    return int(amount) if amount == amount.to_integral_value() else float(amount)


def public_row(values):
    name, score, tier, driver, amount = values
    if name not in PUBLIC_ACCOUNTS.values() or type(score) is not int or not 0 <= score <= 100:
        raise ValueError("Unknown demo identity or invalid score")
    if tier not in {"healthy", "watch", "risk"} or driver not in DRIVERS:
        raise ValueError("Unexpected tier or driver from the demo mart")
    return dict(zip(FIELDS, (name, score, tier, driver, public_amount(amount)), strict=True))


def render_snapshot(rows, root: Path = ROOT) -> str:
    accounts = [public_row(row) for row in rows]
    if len(accounts) != len(PUBLIC_ACCOUNTS) or {r["account_name"] for r in accounts} != set(PUBLIC_ACCOUNTS.values()):
        raise ValueError("Expected exactly the five approved demo accounts; refusing publication")
    payload = {
        "schema_version": 1,
        "source": {"kind": "synthetic_demo", "relation": "marts.mart_account_health",
                   "currency": "USD", "inputs_sha256": inputs_fingerprint(root)},
        "accounts": accounts,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def read_mart():
    # Like other repo scripts, support invocation from the root by filename.
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from pipeline_runtime.postgres import connect_postgres_from_env
    with closing(connect_postgres_from_env()) as conn:
        conn.set_session(readonly=True)
        with conn.cursor() as cursor:
            cursor.execute(QUERY, (list(PUBLIC_ACCOUNTS), list(PUBLIC_ACCOUNTS.values()), len(PUBLIC_ACCOUNTS)))
            return cursor.fetchall()


def check_or_write(content: str, *, write: bool, path: Path = SNAPSHOT) -> None:
    if write:
        # The checked-in snapshot changes only when explicitly requested.
        path.write_text(content, encoding="utf-8", newline="\n")
    elif not path.is_file() or path.read_text(encoding="utf-8") != content:
        raise ValueError("Missing or stale public snapshot. Review demo inputs, then use --write and inspect the diff.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="compare the live demo mart with the committed artifact")
    mode.add_argument("--write", action="store_true", help="replace artifact with a reviewed synthetic mart projection")
    args = parser.parse_args()
    check_or_write(render_snapshot(read_mart()), write=args.write)
    print("Wrote public Account Health snapshot." if args.write else "Public Account Health snapshot matches the mart.")


if __name__ == "__main__":
    main()
