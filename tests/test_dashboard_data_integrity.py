from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from nextgen_dashboard.backend import main
from nextgen_dashboard.backend.data_source import DataSourceError
from nextgen_dashboard.backend.marketing_attribution import attribute_campaigns, eligible_campaign_sales
from nextgen_dashboard.backend.repository import SalesRepository


def write_sales(folder, amount, *, extra_day=None):
    rows = [
        ("L1", "O1", "2024-01-01", 0, "cancelled"),
        ("L2", "O2", "2024-02-01", amount, "completed"),
    ]
    if extra_day:
        rows.append(("L3", "O3", extra_day, 3, "completed"))
    records = [
        dict(order_line_id=line, order_id=order, order_date=day, sales_amount=value,
             status=status, quantity=1, unit_price=value, gross_sales_amount=value,
             sales_key=line, customer_key="c", product_key="p", customer_id="C", product_id="P")
        for line, order, day, value, status in rows
    ]
    pd.DataFrame(records).to_csv(folder / "marts.fct_sales.csv", index=False)
    (folder / "marts.dim_customer.csv").write_text("customer_key,customer_name,city,state\nc,Example,Santos,SP\n")
    (folder / "marts.dim_product.csv").write_text("product_key,product_name,category\np,Sample,Category\n")


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("DASHBOARD_SOURCE_MODE", "local")
    monkeypatch.setenv("LOCAL_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("NEXTGEN_SKIP_PREWARM", "1")
    ticks = [10.0]
    repo = SalesRepository(ttl_seconds=5, clock=lambda: ticks[0])
    monkeypatch.setattr(main, "repository", repo)
    main._clear_dashboard_cache()
    with TestClient(main.app, raise_server_exceptions=False) as client:
        yield SimpleNamespace(client=client, folder=tmp_path, repo=repo, ticks=ticks)
    main._clear_dashboard_cache()


def test_local_readiness_distinguishes_liveness_and_missing_data(app):
    assert app.client.get("/api/live").status_code == 200
    reply = app.client.get("/api/health")
    assert reply.status_code == 503 and reply.json()["status"] == "error"
    for endpoint in ("/api/meta/filters", "/api/dashboard", "/api/revenue"):
        assert app.client.get(endpoint).status_code == 503
    write_sales(app.folder, 11)
    assert app.client.get("/api/health").json()["status"] == "ok"
    assert app.client.get("/api/revenue?start_date=2025-01-01&end_date=2024-01-01").status_code == 400


def test_empty_or_invalid_dates_do_not_escape_as_nat(app):
    write_sales(app.folder, 11)
    file = app.folder / "marts.fct_sales.csv"
    rows = pd.read_csv(file)
    rows["order_date"] = "not-a-date"
    rows.to_csv(file, index=False)
    assert app.client.get("/api/meta/filters").status_code == 503
    assert app.client.get("/api/health").status_code == 503
    rows.iloc[:0].to_csv(file, index=False)
    assert app.client.get("/api/meta/filters").status_code == 503


def test_snapshot_and_response_change_together_without_restart(app):
    write_sales(app.folder, 11)
    path = "/api/dashboard?page=revenue&start_date=2024-01-01&end_date=2024-02-01"
    before = app.client.get(path)
    assert before.status_code == 200, before.text
    assert app.repo.customer_first_purchase().at["C"] == pd.Timestamp("2024-02-01")
    write_sales(app.folder, 21, extra_day="2024-02-03")
    assert app.client.get("/api/meta/filters").json()["max_date"] == "2024-02-01"
    assert app.client.get(path).json() == before.json()
    app.ticks[0] += 5
    assert app.client.get("/api/meta/filters").json()["max_date"] == "2024-02-03"
    after = app.client.get(path)
    assert after.status_code == 200 and after.json()["cards"] != before.json()["cards"]
    assert app.repo.snapshot().frame.sales_amount.sum() == 24


def test_expired_unavailable_snapshot_is_not_reported_ready(app):
    write_sales(app.folder, 11)
    assert app.client.get("/api/health").status_code == 200
    (app.folder / "marts.fct_sales.csv").unlink()
    app.ticks[0] += 5
    assert app.client.get("/api/health").status_code == 503
    assert app.client.get("/api/dashboard?page=sales").status_code == 503


def test_concurrent_readers_share_one_snapshot_per_generation(app, monkeypatch):
    write_sales(app.folder, 5)
    original = app.repo.data_source.load_sales_model
    loads = []
    def counted():
        loads.append(1)
        return original()
    monkeypatch.setattr(app.repo.data_source, "load_sales_model", counted)
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(lambda _: app.repo.snapshot().revision, range(8))) == [1] * 8
    assert len(loads) == 1


def test_database_marketing_failure_never_uses_demo_fixture(monkeypatch):
    monkeypatch.setenv("DASHBOARD_SOURCE_MODE", "database")
    repo = SalesRepository()
    def failed(*args):
        raise OperationalError("read", None, Exception("offline"))
    monkeypatch.setattr(repo.data_source, "read_relation", failed)
    monkeypatch.setattr(repo, "_marketing_from_fixture", lambda *_: pytest.fail("must not call local fallback"))
    with pytest.raises(DataSourceError, match="Marketing data could not be loaded"):
        repo.load_marketing_model()


def test_local_marketing_corrupt_export_never_uses_fixture(app, monkeypatch):
    path = app.folder / "marts.mart_marketing_efficiency.csv"
    path.write_text('"unterminated header')
    monkeypatch.setattr(app.repo, "_marketing_from_fixture", lambda *_: pytest.fail("must not replace corrupt data"))
    with pytest.raises(DataSourceError):
        app.repo.load_marketing_model()


def test_local_attribution_matches_campaign_grain_and_preserves_positive_revenue():
    campaigns = pd.DataFrame({
        "campaign_id": ["A","B","C"], "target_city": ["SANTOS","santos","Other"],
        "start_date": ["2024-01-01"] * 3, "end_date": [None,"2024-01-31",None],
        "spend": [10,10,0], "budget": [100,100,100],
    })
    sales = pd.DataFrame({
        "order_line_id": ["L1","L2","L3","L4","L5","L6"], "order_id": ["O","O","X","N","Z","F"],
        "customer_id": ["one","one","two","one","three","future"],
        "order_day": pd.to_datetime(["2024-01-03"] * 5 + ["2024-02-02"]),
        "sales_amount": [100,20,80,-9,0,60], "city": ["Santos","santos","SANTOS","Santos","Santos","santos"],
    })
    lines = eligible_campaign_sales(campaigns,sales,as_of="2024-01-31")
    assert lines.groupby("order_line_id").allocated_revenue.sum().to_dict() == {"L1":100,"L2":20,"L3":80}
    result = attribute_campaigns(campaigns,sales,eligible=lines).set_index("campaign_id")
    assert result.attributed_revenue.to_dict() == {"A":100,"B":100,"C":0}
    assert result.attributed_orders_count.to_dict() == {"A":2,"B":2,"C":0}
    assert result.attributed_customers_count.to_dict() == {"A":2,"B":2,"C":0}
    assert result.roas.to_dict() == {"A":10,"B":10,"C":0}


@pytest.mark.parametrize("setting", [None, "1", "invalid"])
def test_lazy_lifespan_reads_nothing_until_first_dashboard(tmp_path, monkeypatch, setting):
    monkeypatch.setenv("DASHBOARD_SOURCE_MODE", "local")
    monkeypatch.setenv("LOCAL_DATA_DIR", str(tmp_path))
    if setting is None:
        monkeypatch.delenv("NEXTGEN_SKIP_PREWARM", raising=False)
    else:
        monkeypatch.setenv("NEXTGEN_SKIP_PREWARM", setting)
    write_sales(tmp_path, 11)
    repo = SalesRepository(ttl_seconds=300)
    monkeypatch.setattr(main, "repository", repo)
    loads = []
    read_model = repo.data_source.load_sales_model

    def counted():
        loads.append(1)
        return read_model()

    monkeypatch.setattr(repo.data_source, "load_sales_model", counted)
    # Give this TestClient its own response caches; leave other tests' state alone.
    monkeypatch.setattr(main, "dashboard_response_cache", type(main.dashboard_response_cache)())
    monkeypatch.setattr(main, "detail_response_cache", type(main.detail_response_cache)())
    with TestClient(main.app) as client:
        assert client.get("/").status_code == 200
        assert not loads and not main.dashboard_response_cache
        first = client.get("/api/dashboard", params={"page": "sales"})
        again = client.get("/api/dashboard", params={"page": "sales"})
        assert first.status_code == again.status_code == 200
        assert first.json() == again.json()
        assert len(loads) == len(main.dashboard_response_cache) == 1


def test_explicit_zero_runs_the_existing_warmup_during_startup(monkeypatch):
    calls = []
    monkeypatch.setenv("NEXTGEN_SKIP_PREWARM", "0")
    monkeypatch.setattr(main, "_warm_default_dashboard_cache", lambda: calls.append("primed"))
    assert not calls
    with TestClient(main.app) as client:
        assert calls == ["primed"]
        assert client.get("/").status_code == 200 and calls == ["primed"]
