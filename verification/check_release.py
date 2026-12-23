"""Verify the rebuilt warehouse, real HTTP responses and actual Pages upload directory."""
import argparse
import json
import os
import socket
import subprocess
import sys
import time
from contextlib import closing, contextmanager
from decimal import Decimal as D
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from .source_oracle import ROOT, registered_profile, retail, source_contract, synthetic_accounts


class Mismatch(ValueError):
    pass


class Evidence:
    def __init__(self):
        self.checks = {}

    def equal(self, label, expected, observed):
        if isinstance(expected, (D, int)) and not isinstance(expected, bool):
            ok = observed is not None and abs(D(str(observed))-D(expected)) <= D(".000001")
        else:
            ok = expected == observed
        self.checks[label] = {"expected":expected,"observed":observed,"pass":ok}
        if not ok:
            raise Mismatch(f"{label}: expected {expected!r}, observed {observed!r}")

    def rejects(self, label, expected, altered):
        probe = Evidence()
        try:
            probe.equal(label, expected, altered)
        except Mismatch:
            self.checks["negative/"+label] = {"expected":expected, "rejected":altered, "pass":True}
            return
        raise Mismatch(f"{label}: known-wrong alternative was not rejected")


@contextmanager
def live_api():
    # Run the real HTTP server on a private ephemeral port. No fixture monkeypatching.
    import http.client
    with socket.socket() as listener:
        listener.bind(("127.0.0.1",0)); listener.listen()
        base = f"http://127.0.0.1:{listener.getsockname()[1]}"
        env = {**os.environ,"DASHBOARD_SOURCE_MODE":"database","NEXTGEN_SKIP_PREWARM":"1"}
        server = subprocess.Popen([sys.executable,"-m","uvicorn","nextgen_dashboard.backend.main:app",
                                  "--fd",str(listener.fileno()),"--log-level","warning"], cwd=ROOT,
                                  pass_fds=(listener.fileno(),),env=env)
        def get(path, **params):
            with urlopen(base+path+("?" + urlencode(params) if params else ""), timeout=40) as result:
                return json.loads(result.read())
        try:
            for _ in range(50):
                if server.poll() is not None:
                    raise RuntimeError("API terminated during startup")
                try:
                    with urlopen(base+"/api/live", timeout=1) as response:
                        if response.status==200:
                            break
                except (OSError,http.client.HTTPException):
                    time.sleep(.1)
            else:
                raise RuntimeError("API not ready")
            get("/api/health")  # A live process without a readable real mart is not enough.
            yield get
        finally:
            server.terminate()
            try:
                server.wait(10)
            except subprocess.TimeoutExpired:
                server.kill(); server.wait()


class Visible(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.samples, self.key = {}, None
        self.feed(path.read_text())

    def handle_starttag(self, tag, attrs):
        if tag=="output":
            self.key = dict(attrs)["data-check"]
            if self.key in self.samples:
                raise Mismatch(f"Duplicate guide output {self.key}")
            self.samples[self.key]=""

    def handle_data(self, text):
        if self.key:
            self.samples[self.key]+=text

    def handle_endtag(self, tag):
        if tag=="output":
            self.key=None


def sql_amounts(cursor,scope,stage):
    # Check the independently loaded amounts; do not reconstruct the reported mart
    # values from its own unit_price (that would hide a bad gross/net column).
    if stage=="raw":
        origin = """raw.orders_raw f left join raw.customers_raw c using (customer_id)
                    left join raw.products_raw p using (product_id)"""
        gross = "round(f.total_amount::numeric,2)"
        credits = f"case when f.status='cancelled' then {gross} else 0 end"
        net = f"case when f.status<>'cancelled' then {gross} else 0 end"
    elif stage=="mart":
        origin = """marts.fct_sales f left join marts.dim_customer c using (customer_key)
                    left join marts.dim_product p using (product_key)"""
        gross,credits,net = "f.gross_sales_amount","f.cancelled_sales_amount","f.sales_amount"
    else:
        raise ValueError(stage)
    cursor.execute(f"""select count(*),count(distinct f.order_line_id),count(distinct f.order_id),
         coalesce(sum(f.quantity),0),coalesce(sum({gross}),0),coalesce(sum({credits}),0),coalesce(sum({net}),0)
         from {origin} where f.order_date::date between %s::date and %s::date
         and (%s::text is null or c.city=%s) and (%s::text is null or p.category=%s)""",
        (scope["start"],scope["end"],scope.get("city"),scope.get("city"),scope.get("category"),scope.get("category")))
    return dict(zip(("rows","line_ids","orders","units","gross","credits","net"),cursor.fetchone(),strict=True))


def cards(payload):
    return {row["key"]:row["value"] for row in payload["cards"]}


def sales_checks(e,cursor,api,scopes,expected):
    for scope in scopes:
        sid = scope["id"]; values = expected[sid]
        for stage in ("raw","mart"):
            observed = sql_amounts(cursor,scope,stage)
            for key,v in values.items():
                e.equal(f"{sid}/{stage}/{key}",v,observed[key])
        params = dict(start_date=scope["start"],end_date=scope["end"])
        if "city" in scope:
            params["cities"]=scope["city"]
        if "category" in scope:
            params["categories"]=scope["category"]
        sales = cards(api("/api/dashboard",page="sales",**params))
        revenue = cards(api("/api/revenue",**params))
        orders = values["orders"]; gross=values["gross"]
        expected_sales = {"sales_amount":values["net"],"orders_count":orders,
                          "average_ticket":values["net"]/orders if orders else 0,
                          "avg_items_per_order":D(values["units"])/orders if orders else 0}
        for k,v in expected_sales.items():
            e.equal(f"{sid}/http/sales/{k}",v,sales[k])
        for k,v in {"revenue_in_window":values["net"],"gross_sales_amount":gross,
                    "cancellation_rate":100*values["credits"]/gross if gross else 0}.items():
            e.equal(f"{sid}/http/revenue/{k}",v,revenue[k])


def forecast_checks(e,api,months):
    jan,feb = months["2025-01"],months["2025-02"]
    expected_periods = [f"2025-{m:02}" for m in range(1,6)]
    for mode in ("Base","Conservative","Upside"):
        payload=api("/api/dashboard",page="predictive",start_date="2025-01-01",end_date="2025-02-28",scenario_mode=mode)
        points=payload["trend"]
        e.equal(f"forecast/{mode}/periods",expected_periods,[p["period_key"] for p in points])
        e.equal(f"forecast/{mode}/is_projection",[False,False,True,True,True],[p["is_projection"] for p in points])
        values = [jan,feb]+[max(D(0),feb+h*(feb-jan)) for h in range(1,4)]
        for key,actual,point in zip(expected_periods,values,points,strict=True):
            e.equal(f"forecast/{mode}/{key}",actual,point["current_value"])
        e.equal(f"forecast/{mode}/card",values[2],cards(payload)["next_month_revenue_forecast"])
    e.rejects("toy-120-must-not-be-real-month-forecast",values[2],120)


def operations_checks(e,api,cursor,artifact):
    expected=synthetic_accounts()
    p=api("/api/account-health");e.equal("account/http/status","ok",p["status"])
    served=p["account_table"]["rows"]
    e.equal("account/http/order",[r["account_name"] for r in expected],[r["values"]["account"] for r in served])
    snapshot=json.loads((artifact/"data/account-health.json").read_text(),parse_float=D)
    e.equal("account/staged-projection",expected,snapshot["accounts"])
    for row,item in zip(expected,served,strict=True):
        v=item["values"];tag="account/http/"+row["account_name"]
        for src,field in [("health_score","score"),("outstanding_amount","outstanding")]:
            e.equal(tag+"/"+field,row[src],v[field].replace(",",""))
        e.equal(tag+"/tier",row["health_tier"],v["tier"])
        e.equal(tag+"/driver",row["primary_risk_driver"],v["driver"])
    # The exporter also verifies every approved row of the rebuilt mart against this snapshot.
    profile=registered_profile(); result=api("/api/source-health")
    e.equal("sources/http/status","ok",result["status"])
    c=cards(result)
    for key,number in {"sources_loaded":len(profile),"rows_loaded":sum(r for r,d,n in profile.values()),
                       "duplicate_keys":sum(d for r,d,n in profile.values()),
                       "null_values":sum(sum(n.values()) for r,d,n in profile.values())}.items():
        e.equal("sources/http/"+key,number,c[key].replace(",",""))
    observed = {(r["values"]["source"],r["values"]["column"]):int(r["values"]["value"].replace(",",""))
                for r in result["profile_table"]["rows"] if r["values"]["metric"]=="null_count"}
    known = {(name,field):n for name,(_,_,columns) in profile.items() for field,n in columns.items()}
    e.equal("sources/http/nulls-by-registered-column",sorted([*k,v] for k,v in known.items()),sorted([*k,v] for k,v in observed.items()))
    cursor.execute("select count(*) from marts.mart_account_health")
    e.equal("account/mart/unique-account-grain",len(expected),cursor.fetchone()[0])
    return expected,profile


def artifact_checks(e,artifact,v,accounts,profile):
    shells=Visible(artifact/"business-rules.html").samples
    n=v["orders"];g=v["gross"]
    values=dict(gross=f"{g:,.2f}",credits=f"{v['credits']:,.2f}",net=f"{v['net']:,.2f}",orders=f"{n:,}",
                ticket=f"{v['net']/n:,.2f}",balance=f"{sum(r['outstanding_amount'] for r in accounts):,.0f}",
                forecast=", ".join(str(110+h*(110-100)) for h in range(1,4)))
    for tier in ("healthy","watch","risk"):
        values[tier]=str(sum(r["health_tier"]==tier for r in accounts))
    rows,dupes,missing=profile["support_tickets_json"]
    values.update({"items-per-order":f"{v['units']/n:.2f}","cancel-rate":f"{100*v['credits']/g:.2f}%",
                   "mean-score":f"{sum(r['health_score'] for r in accounts)/len(accounts):.1f}","support-rows":str(rows),
                   "duplicate-keys":str(dupes),"missing-cells":str(sum(missing.values()))})
    e.equal("staged-guide/declared-outputs",sorted(values),sorted(shells))
    for k,s in values.items():
        e.equal("staged-guide/"+k,s,shells[k])


def verify(artifact,e):
    from pipeline_runtime.postgres import connect_postgres_from_env
    contract=source_contract()
    values,months=retail(contract["scopes"])
    with closing(connect_postgres_from_env()) as conn, live_api() as api:
        conn.set_session(readonly=True)
        with conn.cursor() as cursor:
            sales_checks(e,cursor,api,contract["scopes"],values)
            forecast_checks(e,api,months)
            accounts,profile=operations_checks(e,api,cursor,artifact)
            artifact_checks(e,artifact,values["all"],accounts,profile)
            # Read-only alternatives over actual rebuilt mart, never mutate the user's database.
            cursor.execute("select sum(gross_sales_amount),count(*) from marts.fct_sales")
            gross,rows=cursor.fetchone()
            e.rejects("gross-as-net",values["all"]["net"],gross)
            e.rejects("line-count-as-orders",values["all"]["orders"],rows)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--artifact",required=True,type=Path)
    cli.add_argument("--report",required=True,type=Path)
    args=cli.parse_args(); evidence=Evidence()
    status="failed"; error=None
    try:
        verify(args.artifact,evidence)
        status="passed"
    except Exception as exc:
        error=str(exc)
        raise
    finally:
        contract=json.loads((ROOT/"verification/contract.json").read_text())
        args.report.write_text(json.dumps({"status":status, "error":error, "revision":os.getenv("GITHUB_SHA"),
            "contract_version":contract["version"],"input_hashes":contract["sources"],"checks":evidence.checks},indent=2,default=str)+"\n")
    print(f"Validated {len(evidence.checks)} comparisons and negative controls; report: {args.report}")
