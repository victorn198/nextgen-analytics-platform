# NextGen Dashboard

Custom analytics web app built on top of the project warehouse and metric layer.

## Why This Module Exists

The repository already includes dbt and a custom analytics backend, but this module pushes the
portfolio further by showing application-oriented analytics delivery:

- backend API design with FastAPI
- frontend state handling without Streamlit
- shared filters across multiple dashboard pages
- period-over-period KPI logic
- drilldown interactions for deeper analysis

## Stack

- `backend/`: FastAPI service layer
- `frontend/`: plain HTML, CSS, and JavaScript
- `repository.py`: filter and date-window orchestration
- `dashboard_service.py`: KPI and trend payload builders
- `data_source.py`: warehouse access and fallback handling

## Available Pages

- `Executive Scorecard`
- `Sales Overview`
- `Revenue Trends`
- `Marketing Efficiency`
- `Predictive Outlook`
- `Customer Segmentation`
- `Retention Cohorts`
- `Product Performance`
- `Order Flow Operations`
- `Source Health`
- `Account Health`

## Current UX Features

- lateral navigation inside the app
- global filters for date range, category, city, and comparison granularity
- same-window versus previous-window comparisons
- sales drilldown: click a period to open daily comparison in place
- source health: inspect registered source loads, duplicate keys, null counts,
  and batch metadata
- account health: inspect CRM account ownership, billing risk, support pressure,
  ecommerce activity, health tiers, risk drivers, and operational watchlist
  priority
- no Streamlit dependency

## Run

From repository root:

```bash
uvicorn nextgen_dashboard.backend.main:app --reload --port 8601
```

Open `http://127.0.0.1:8601`

### Startup and first interaction

The default is lazy: serve the desktop first; load the sales snapshot when a
data request needs it, and build each dashboard payload when its page is opened.
The metadata and first dashboard request may take longer than repeated views.
`NEXTGEN_SKIP_PREWARM=1` explicitly selects this behavior.

For an always-on worker where startup delay is preferable to a first-view miss,
set `NEXTGEN_SKIP_PREWARM=0` in the process environment or local `.env` and
restart. It will attempt to warm all nine default page payloads before serving.
Existing installations that already set `0` keep their previous behavior.
Neither mode replaces data readiness: use `/api/health` for required sales data.


## Test

```bash
pytest tests/test_nextgen_dashboard_api.py
```

## Endpoints

- `GET /api/health`
- `GET /api/meta/filters`
- `GET /api/dashboard?page=executive|sales|revenue|marketing|predictive|customers|retention|products|operations`
- `GET /api/dashboard?page=sales&granularity=Month&drilldown_period_key=2026-03`
- `GET /api/revenue?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD&granularity=Month`
- `GET /api/source-health`
- `GET /api/account-health`

Optional repeated query params:

- `categories=electronics&categories=jewelery`
- `cities=New York`

## What This Adds To The Portfolio

This module shows that the project is not limited to warehouse modeling. It
also demonstrates API design, frontend integration, reusable analytics logic,
and a migration path away from low-code dashboard frameworks.
