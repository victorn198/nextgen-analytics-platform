# Workspace map

[Contributor entry and local instruction boundary](docs/agent-context/entry.md)

| Task | Working contract |
| --- | --- |
| Add a registered feed; trace a source column into a dbt mart | [Ingestion and warehouse](dbtproject/CONTEXT.md) |
| Change a dashboard metric, an API response, or an interactive view | [Analytics application](nextgen_dashboard/CONTEXT.md) |
| Update the public product tour | [Static tour](docs/agent-context/public-tour.md) |
| Work on the separate GitHub-to-Power BI portfolio | [Standalone project runbook](powerbi-api-portfolio/README.md) |

Use [lineage](docs/DATA_LINEAGE.md) for cross-layer questions and the [quality workflow](.github/workflows/quality.yml) for the executable integration gates. A tour preview is not evidence that the warehouse built or that a semantic change was reviewed.
