# Workspace map

[Contributor entry and local instruction boundary](docs/agent-context/entry.md)

| Task | Working contract |
| --- | --- |
| Add a registered feed; trace a source column into a dbt mart | [Ingestion and warehouse](dbtproject/CONTEXT.md) |
| Fix readiness, refresh behavior, a dashboard metric or an interactive view | [Analytics application](nextgen_dashboard/CONTEXT.md) |
| Decide where a metric should run or evaluate an offline engine | [Analytics serving decision and adoption criteria](docs/decisions/analytics-serving.md) |
| Update the public product tour | [Static tour](docs/agent-context/public-tour.md) |
| Start the live product or change where it runs | [Setup](SETUP_GUIDE.md) and [deployment boundaries](docs/DEPLOYMENT.md) |
| Recheck a portfolio claim or timing result | [Account Health decision and SQL](docs/ACCOUNT_HEALTH_CASE_STUDY.md) and [quality gates](docs/QUALITY_GATES.md) |
| Work on the separate GitHub-to-Power BI portfolio | [Standalone project runbook](powerbi-api-portfolio/README.md) |

Use [lineage](docs/DATA_LINEAGE.md) for cross-layer questions and the [quality workflow](.github/workflows/quality.yml) for the executable integration gates. A tour preview is not evidence that the warehouse built or that a semantic change was reviewed.
