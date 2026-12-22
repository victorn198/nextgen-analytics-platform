# Decision: one warehouse, two ways to read it

**Decision (2026-12-21).** Keep PostgreSQL and dbt as the source of truth for the live analytics product. Serve governed business measures from SQL; keep pandas for interactive exploration and forecasts where it adds value. Consider an immutable, read-only Parquet snapshot queried with DuckDB for an offline demo. This decision does not introduce a new runtime dependency.

## Why this fits NextGen

The product follows an account from a signal to billing, support and transaction evidence. The [warehouse](../../dbtproject/CONTEXT.md) already records input batches, snapshot history and tested marts. The full app exercises those connections; the [static tour](../agent-context/public-tour.md) already serves a recruiter who wants no setup. Replacing PostgreSQL with a local file would not by itself reproduce Source Health, refresh behavior or the SQL evidence behind the dashboard. The public account comparison needs only [five reviewed synthetic rows](../../public-demo/data/account-health.json); the browser never needs database credentials. A broader offline dashboard is a separate, unimplemented proposal.

| Alternative | Decision and trigger to revisit |
|---|---|
| Push all logic into pandas | Do not fork definitions. Put cross-page measures such as campaign allocation and customer acquisition at their declared SQL grain. Keep presentation logic in the app and use the same input fixtures to compare both paths. |
| Replace the warehouse with DuckDB | Prefer DuckDB as a reader of exports, not a second independently built warehouse. Revisit full replacement only for an explicitly single-user, offline product after checking snapshot, freshness and source-health parity. |
| Buy managed ELT or add an orchestrator | The four [registered feeds](../../fivetran_simulator/source_registry.yml) are deterministic fixtures, not live SaaS connectors. They keep the portfolio reproducible without API keys or a scheduler to operate. Add orchestration when there are actual independent refresh schedules, retries or backfills; add a managed connector only against a real source with a freshness requirement and a budget. |

## Measurement, not a migration claim

On the checked-in [100,000-line CSV](../../data/canonical/online_retail_uci_sample.csv), three local implementations produced identical monthly totals: 13 months, 17,441 distinct invoices across those buckets, 2,129,427.54 of [positive, non-cancelled sales](../MEASURE_DICTIONARY.md). Each grouped by invoice month, counted distinct invoice numbers and summed quantity × unit price in cents for positive, non-credit lines.

| Input and calculation | Median time |
|---|---:|
| pandas 2.2.3, four CSV columns, including date parsing | 166.5 ms |
| DuckDB 2.0.1, same CSV, typed scan | 63.4 ms |
| DuckDB 2.0.1, prepared four-column Zstandard Parquet | 18.3 ms |

Seven timed repetitions after warm-up, warm filesystem cache, one DuckDB thread, same machine. The four fields were invoice number, date, quantity and unit price. Parquet creation, service startup, HTTP and concurrent users were **not** measured. This shows a candidate offline read path, not a PostgreSQL comparison or a dashboard speedup.

A separate 90-day mart query grouped monthly net sales and distinct orders by category in PostgreSQL 17.12. On this 100,000-line demo it returned 28 rows (814,587.77 net) in 114 ms on its first measured call and a 73 ms median over seven repeat calls. The database was already running and warm; this is not a cross-engine ranking. It is a baseline for a future *same-query* parity test.

Keep the live API together for now: its [on-demand startup](../../nextgen_dashboard/README.md) reached the first Executive response in 0.89 s versus 4.34 s when nine pages were prebuilt in a controlled local run with the same exported marts. This measures application startup through the first in-process HTTP response, not a cloud SLA or browser rendering. The [desktop entry](../../nextgen_dashboard/frontend/desktop_lab.html) loads the Cartesian chart bundle instead of the full library; reevaluate that choice before introducing a new chart family.

## Gates for the next iteration

1. **SQL pushdown:** start with one slow page and one declared result grain. Run old and proposed paths against the same snapshot: money must reconcile to the cent, distinct counts and cohort maturity must match, and filters must not multiply rows. Compare first load and warm requests on the same hardware; adopt the change when the existing [route budget](../QUALITY_GATES.md) still passes and median latency or peak process memory improves by at least 20%. Check query plans before adding infrastructure.
2. **Full-dashboard offline export:** the [current exporter](../../scripts/export_dashboard_local_data.py) writes three base tables, not a full product snapshot. Ship a new export only if a clean offline run reproduces both the revenue and account-health walkthroughs from the same dbt build. Include the revision, timestamp, row counts, checksums and [dbt lineage manifest](https://docs.getdbt.com/reference/artifacts/manifest-json); label source health as historical, not live. Do not export credentials or customer-level records just to render an aggregate demo.
3. **Reliable refresh before scaling:** test replay, failed refresh and recovery in a disposable database. A rerun must not duplicate an order line; a failed refresh must not leave consumers reading a mix of batches. Retain the previous successful version until the new one passes the source and mart tests.
