"""Read curated input files only: never import dashboard, dbt, ingestion or its helpers."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = "data/canonical/online_retail_uci_sample.csv"
MONEY = D(".01")
HOLIDAYS = ("CHRISTMAS", "EASTER", "HALLOWEEN", "VALENTINE")


def source_contract():
    contract = json.loads((ROOT / "verification/contract.json").read_text())
    for name, expected in contract["sources"].items():
        digest = hashlib.sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        if digest != expected:
            raise ValueError(f"Input changed: {name}. Review source, contract and known examples before changing its pin.")
    return contract


@dataclass
class Slice:
    rows: int = 0
    units: int = 0
    gross: D = D(0)
    credits: D = D(0)
    orders: set = field(default_factory=set)

    def add(self, r):
        units = int(r["Quantity"])
        value = abs(units) * D(r["UnitPrice"]).quantize(MONEY)
        self.rows += 1
        self.units += abs(units)
        self.orders.add(r["InvoiceNo"])
        self.gross += value
        if r["InvoiceNo"].upper().startswith("C") or units < 0:
            self.credits += value

    def amounts(self):
        return dict(rows=self.rows, line_ids=self.rows, orders=len(self.orders), units=self.units,
                    gross=self.gross, credits=self.credits, net=self.gross-self.credits)


def eligible(r):
    return (all(r[k] for k in ("InvoiceNo", "StockCode", "Description", "CustomerID", "InvoiceDate"))
            and D(r["UnitPrice"]) > 0 and int(r["Quantity"]) != 0)


def retail(scopes):
    with (ROOT / CSV).open(encoding="utf-8",newline="") as f:
        rows = [r for r in csv.DictReader(f) if eligible(r)]
    # The chosen city is the unmapped country Japan: no generated city hash is reused.
    country_by_account, description_by_sku = {}, {}
    for r in sorted(rows, key=lambda r: r["InvoiceDate"]):
        country_by_account.setdefault(r["CustomerID"], r["Country"])
        description_by_sku.setdefault(r["StockCode"], r["Description"].upper())
    seasonal = {k for k,v in description_by_sku.items() if any(term in v for term in HOLIDAYS)}
    result = {s["id"]: Slice() for s in scopes}
    months = defaultdict(Slice)
    for r in rows:
        day = r["InvoiceDate"][:10]
        months[day[:7]].add(r)
        for s in scopes:
            if (s["start"] <= day <= s["end"]
                    and ("city" not in s or country_by_account[r["CustomerID"]]==s["city"])
                    and ("category" not in s or r["StockCode"] in seasonal)):
                result[s["id"]].add(r)
    return {k:v.amounts() for k,v in result.items()}, {k:v.gross-v.credits for k,v in months.items()}


def synthetic_accounts():
    def records(kind):
        return [r for page in sorted((ROOT / f"data/sources/{kind}_api").glob("*.json"))
                for r in json.loads(page.read_text())["records"]]
    billing = records("billing")
    tickets = json.loads((ROOT / "data/sources/support_tickets.json").read_text())
    output = []
    for company in records("crm"):
        invoices = [i for i in billing if i["account_id"]==company["account_id"]]
        billed_customers = {i["customer_id"] for i in invoices}
        support = [t for t in tickets if t["customer_id"] in billed_customers]
        statuses = Counter(i["billing_status"] for i in invoices)
        overdue = statuses["past_due"]; open_bills = statuses["open"]+overdue
        open_tickets = sum(t["status"]=="open" for t in support)
        high = sum(t["priority"]=="high" for t in support)
        ratings = [t["satisfaction_score"] for t in support if t["satisfaction_score"] is not None]
        low_rating = bool(ratings and 0 < sum(ratings)/len(ratings) < 3.5)
        customer = company["lifecycle_stage"]=="customer"
        points = min(100,max(0,100-18*overdue-6*open_bills-12*open_tickets-8*high-10*low_rating+5*customer))
        balance = sum((D(str(i["amount_due"]))-D(str(i["amount_paid"])) for i in invoices),D(0))
        driver = "billing_risk" if overdue else "support_risk" if open_tickets or high else "stable" if customer else "commercial_follow_up"
        public = dict(account_name=company["account_name"],health_score=points, outstanding_amount=balance,
                      health_tier="healthy" if points>=85 else "watch" if points>=70 else "risk",primary_risk_driver=driver)
        output.append(((points,-balance,-open_tickets,company["account_id"]),public))
    return [r for _,r in sorted(output)]


def registered_profile():
    import yaml
    registry = yaml.safe_load((ROOT / "fivetran_simulator/source_registry.yml").read_text())["sources"]
    result = {}
    for spec in registry:
        path = ROOT / spec["path"]
        if spec["source_type"] == "file_csv":
            with path.open() as f:
                rows = list(csv.DictReader(f))
        elif spec["source_type"] == "file_json":
            rows = json.loads(path.read_text())
        else:
            rows = [r for p in sorted(path.parent.glob("*.json")) for r in json.loads(p.read_text())["records"]]
        norm = lambda v: "" if v is None else str(v).strip()
        keys = [norm(r.get(spec["primary_key"])) for r in rows]
        nonblank = [k for k in keys if k]
        nulls = {c["name"]:sum(norm(r.get(c["name"]))=="" for r in rows) for c in spec["columns"]}
        result[spec["name"]] = (len(rows),len(nonblank)-len(set(nonblank)),nulls)
    return result
