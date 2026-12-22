# Quality Gates

These gates keep the dashboard explainable, fast, and safe enough to present as
portfolio work.

## 1. API and Semantic Validation

Run:

```powershell
.\scripts\verify-portfolio.ps1
```

This runs the application tests, frontend syntax check, KPI audit, route
benchmark, and maintainability budget. It covers:

- root and health endpoints
- filter metadata
- semantic layer exposure
- all dashboard pages
- proposal workflow
- governed drilldowns

## 2. Maintainability Budget

Run:

```powershell
python scripts/quality_budget.py
npx --yes jscpd@4.0.5 nextgen_dashboard fivetran_simulator mcp_tools scripts pipeline_runtime --min-lines 8 --min-tokens 60 --format python,javascript --ignore "**/__pycache__/**,**/agent_data/**" --threshold 1
```

The CI budget enforces Python modules under 1,900 lines and cyclomatic
complexity at or below 30. The legacy dashboard audit page routine has a
documented temporary budget of 55 because it coordinates independent business
checks; its exception is explicit in `scripts/quality_budget.py` rather than
silently ignored. Duplication must remain below 1% under the same JSCPD scan.

The Python test suite also runs with coverage and requires at least 40% over
the dashboard, pipeline, simulator, MCP, and shared runtime packages. This is
a floor, not a claim that every integration path is fully covered.

## 3. Frontend Syntax

Run:

```powershell
node --check nextgen_dashboard/frontend/app.js
node --check nextgen_dashboard/frontend/desktop_lab.js
node --check public-demo/app.js
node --check public-demo/account-comparison.js
```

This is the minimum guard for JS changes. After rebuilding the demo warehouse, CI also runs `python scripts/export_public_account_health.py --check`. A missing or stale public snapshot fails the build; CI does not rewrite it. See the [static tour contract](agent-context/public-tour.md) for a deliberate refresh and browser checks.

## 4. Dashboard Metric Audit

Run:

```powershell
python scripts/audit_dashboard_metrics.py --summary-only
```

This audit cross-checks KPI math and payload consistency across:

- default monthly and quarterly contexts
- recent 90-day daily context
- top category, city, and combined slices
- predictive scenario ordering and forecast bands
- retention cohort invariants

It exits non-zero when any contract breaks, so it is safe to use in CI.

## 5. Dashboard Benchmark

Run:

```powershell
python scripts/benchmark_dashboard.py --threshold-seconds 1.50
```

Run as its own process against the intended snapshot. FastAPI startup prewarming is
disabled for this tool only. The metadata request loads the sales model, so the
first timed request is a **payload-cache miss**, not warehouse or process cold
start. The benchmark verifies one build on that first request, then zero further
builds on identical requests. It reports the median and maximum of the timed
hits separately. The existing 1.50s gate applies to **both** the first miss and
the hit median for each case.

The default cases cover all nine dashboard pages plus a separate sales request
filtered to a real category from the snapshot. Daily revenue and the base
predictive scenario retain their existing query settings.

## 6. dbt / Warehouse Gate

When changing pipeline logic or marts:

```powershell
cd dbtproject
export DBT_PROFILES_DIR=$(pwd)
dbt run
dbt snapshot
dbt test
```

The GitHub Actions workflow repeats the complete PostgreSQL load, dbt build,
and application verification on every pull request and push to `main`.

## 7. Manual Smoke

Before calling a UI change complete:

1. open `http://127.0.0.1:8601`
2. switch across all pages
3. test at least one drilldown
4. test one filter combination
5. confirm no charts overlap or stall

## Demo Safety Gate

Before exposing the app beyond localhost:

- confirm `NEXTGEN_ALLOWED_ORIGINS` is explicit
- keep `NEXTGEN_ENABLE_AGENT_MUTATIONS=0` unless mutation workflows are
  intentionally under review
- if mutations are enabled, require `NEXTGEN_AGENT_TOKEN` and verify the UI
  actually sends `X-NextGen-Agent-Token`
- confirm `/static/desktop_lab.js.served.bak` and other backup artifacts return `404`

## Offline diagram rendering and dependency audit

The two PNGs in `assets/diagrams/` are checked in. The dashboard, warehouse
and Pages build do not render them or use Pillow. A fresh application install
must not include Pillow, even as a transitive dependency; CI checks the
installed environment separately from the requirements audit. Recreate older
application virtual environments if they still contain it.

The optional `scripts/render_portfolio_diagrams.py` utility stops before
importing Pillow while [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
has no reviewed fixed stable release. Do not install a vulnerable version to
regenerate the diagrams. To restore regeneration, verify a fixed release against
the advisory, pin it in an isolated authoring environment, validate both PNGs,
and record the version in the script. Do not add it back to the app requirements.

## Merge Standard

A meaningful change should not be merged unless:

- tests pass
- coverage remains at or above the configured floor
- syntax checks pass
- complexity, module-size, and duplication budgets pass
- dependency audit has no known vulnerabilities
- benchmark stays within threshold
- the change remains explainable in business terms

This project is not optimized for novelty alone. It is optimized for
defensible analytics work.
