<h1 align="center">NextGen Analytics Platform</h1>

<p align="center">
  Which account should the commercial team call first, and why? A PostgreSQL and dbt case study that traces billing and support signals to a decision in a FastAPI dashboard.
</p>

<p align="center">
  <a href="https://victorn198.github.io/nextgen-analytics-platform/"><strong>Explore the Account Health demo</strong></a>
  · <a href="README.pt.md">Português</a>
  · <a href="assets/gallery/nextgen-demo.webm">22-second recording</a>
  · <a href="docs/DEMO_SCRIPT.md">Demo script</a>
</p>

<p align="center">
  <a href="https://github.com/victorn198/nextgen-analytics-platform/actions/workflows/quality.yml"><img alt="Pipeline quality" src="https://github.com/victorn198/nextgen-analytics-platform/actions/workflows/quality.yml/badge.svg"></a>
  <img alt="Python" src="https://img.shields.io/badge/Python-analytics-3776AB?logo=python&logoColor=white">
  <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-warehouse-4169E1?logo=postgresql&logoColor=white">
  <img alt="dbt" src="https://img.shields.io/badge/dbt-modeling-FF694B?logo=dbt&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-semantic%20API-009688?logo=fastapi&logoColor=white">
</p>

[How to read the numbers](https://victorn198.github.io/nextgen-analytics-platform/business-rules.html): account priority, sales, source checks, forecasts and worked examples. The local desktop offers the same guide offline.

The public tour needs no setup: compare any two of five synthetic accounts by queue position, risk driver and outstanding balance, or browse four captured views. The comparison uses a frozen warehouse snapshot. To query the warehouse or use the full dashboard filters and actions, [run the local app](#run-locally).

![NextGen analytics product](./assets/social-preview.png)

## The business challenge

Revenue alone does not explain which accounts require attention. Commercial teams need to combine billing exposure, support pressure, customer activity, and purchasing behavior without losing metric governance or source traceability.

NextGen provides an investigation workflow that answers:

- Which accounts need attention now, and which signal created the priority?
- Where are revenue and product concentration creating commercial risk?
- Are source failures or quality issues affecting trusted metrics?
- Can an analyst move from an executive signal to the underlying account or record?

## Strongest decision workflow: Account Health

![Account Health watchlist](./assets/gallery/desktop-account-health.png)

The Account Health mart combines CRM, billing, support, and ecommerce signals into an explainable watchlist. Users can identify the account, inspect the reason for risk, compare context, and register a follow-up action.

**A decision you can check.** Two accounts in the demo fixtures score 76/100 (Watch). SignalWorks SaaS ranks ahead of Metro Foods because it has US$3,100 outstanding versus US$840. Route the overdue invoice to the account owner for review; the balance is exposure, not revenue recovered. [Trace the records, scoring rule and query](docs/ACCOUNT_HEALTH_CASE_STUDY.md#worked-example-a-tie-on-score).

## Product experience

<p align="center">
  <img src="./assets/gallery/desktop-sales-overview.png" width="49%" alt="Revenue and product analysis">
  <img src="./assets/gallery/desktop-source-health.png" width="49%" alt="Source health and data quality">
</p>

- **Revenue and product decisions:** net sales, Pareto/ABC, ticket, retention, and commercial concentration.
- **Source Health:** registered loads, duplicate keys, null profiling, and promotion readiness.
- **Investigation tools:** Spotlight, Compare, Bookmarks, Recent activity, and Action Board.
- **Governed intake:** isolated CSV/JSON preview and profiling before a source can affect certified KPIs.

## Architecture

For contributor tasks, use the [agent entry](docs/agent-context/entry.md) or go directly to the [workspace map](CONTEXT.md).

```mermaid
flowchart LR
    A[Retail CSV and API fixtures] --> B[Python ingestion and profiling]
    B --> C[(PostgreSQL raw layer)]
    C --> D[dbt staging, snapshots, and marts]
    D --> E[Semantic metric contracts]
    E --> F[FastAPI]
    F --> G[Desktop analytics interface]
    D --> H[dbt tests and monitoring]
```

Orders, CRM, billing, support, and marketing data are modeled at explicit grains. dbt tests and snapshots protect the path from raw ingestion to decision-ready marts.

Explore the [architecture](./docs/ARCHITECTURE.md), [data lineage](./docs/DATA_LINEAGE.md), [dbt models](./docs/DBT_MODELS.md), and [metric dictionary](./docs/MEASURE_DICTIONARY.md).

## Engineering evidence

- 100,000 public retail transaction lines with governed raw, staging, mart, and semantic layers.
- PostgreSQL warehouse modeled and tested with dbt, including snapshots.
- Multi-source account-health mart across CRM, billing, support, and ecommerce fixtures.
- FastAPI contracts for certified analytics delivery.
- Automated API tests, metric audit, dbt tests, and dashboard performance benchmark.
- Security controls for CORS, mutations, tokens, asset access, and atomic governed-state writes.
- Windows launcher for environment setup, warehouse build, tests, and demo startup.

## Run locally

### Fastest Windows path

```powershell
git clone https://github.com/victorn198/nextgen-analytics-platform.git
cd nextgen-analytics-platform
.\scripts\run-demo.ps1
```

For this launcher, install Git and Python 3.11 (the CI version) and start Docker Desktop with Compose. It creates a local environment, loads the fixtures into PostgreSQL, builds and tests the dbt models, then opens Account Health on port 8601. Use a disposable demo database: the loader performs a full refresh.

Using native PostgreSQL or a POSIX shell? Follow the [manual setup and smoke check](SETUP_GUIDE.md). The [quality workflow](.github/workflows/quality.yml) lists the integration gates.

## Data disclosure

The ecommerce layer uses 100,000 historical [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) transaction lines. Dates were shifted for the demo; the charts do not describe current trading. CRM, billing, support and marketing records are simulated. See the [sample construction](docs/CANONICAL_DATASET.md).

## AI collaboration

AI assisted repetitive implementation, refactoring, testing, documentation, and review. Business framing, metric definitions, acceptance criteria, and final validation remained human decisions. See the full [AI collaboration disclosure](./docs/AI_COLLABORATION_DISCLOSURE.md).

## Portfolio references

- [Account Health case study](./docs/ACCOUNT_HEALTH_CASE_STUDY.md)
- [Interview walkthrough](./docs/DEMO_SCRIPT.md)
- [Predictive outlook method](./docs/PREDICTIVE_OUTLOOK_METHOD.md)
- [Statistical analytics stack](./docs/STATISTICAL_ANALYTICS_STACK.md)
- [Security](./SECURITY.md)
