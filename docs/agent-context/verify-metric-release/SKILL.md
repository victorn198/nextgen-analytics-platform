---
name: verify-nextgen-metric-release
description: Run independent source-to-release reconciliation after a metric, filter, source, or public example changes.
---

# Verify a metric release

Start from the stakeholder decision and its grain, not from an existing dashboard total. The public method and worked examples live in [the guide](../../../public-demo/business-rules.html). The [versioned evidence contract](../../../verification/contract.json) pins the reviewed inputs and names the business rules, units and scopes.

| Surface | Check | Why independent |
|---|---|---|
| Sales, credits, distinct orders and average ticket | Six scopes, including a category, country-backed city, month boundary, credit-only day and empty day. Compare CSV totals to raw SQL, stored dbt mart measures and HTTP sales and revenue routes. | Oracle reads accepted historical lines with Python stdlib/Decimal, not loader, mart fields or dashboard code. Raw and mart comparisons deliberately read reported amount columns, not identical reconstructed formulas. |
| Operational priority | Rebuild five scores, balances, tiers, risk drivers and queue order from paginated CRM/billing and support fixtures. Compare staged JSON, HTTP and existing mart exporter. | File-based scoring and sums do not use mart SQL; mart-to-JSON exporter independently enforces field allowlist and provenance. |
| Source Health | Independently count loaded fixture rows and null cells by registered field; compare real HTTP. A focused regression supplies an active and retired set of profile results and proves that retired nulls must not enter either card or detail. | File oracle does not call the ingestion profiler. A retained/removed source fixture is a deliberate boundary test, not claimed observed production data. |
| Predictive Outlook | Reconcile two historical months of actual Net Sales against the source and verify three future months, flags, scenarios and next-month card. | Independent short-history linear arithmetic; explicitly rejects the toy guide forecast as a real estimate. Does **not** validate long-history model accuracy. |
| Pages release | Parse the visible, staged HTML outputs and the actual staged account JSON. Upload this same directory only after all gates pass; deploy depends on verify in the same GitHub run. | Static screenshots are illustrations; no claim of verifying numbers embedded in image pixels. Existing tour packaging tests prevent other data from being published. |

## Reproduce

1. Use a fresh disposable database and the pinned Python 3.11 environment in [Portfolio quality](../../../.github/workflows/quality.yml). Follow that workflow's setup, source loading, dbt build and tests. Do not run a refresh against a production database.
2. Run from repository root; keep proof outside the Pages directory:

       python scripts/export_public_account_health.py --check
       python scripts/build_public_tour.py /tmp/nextgen-site-new
       python -m verification.check_release --artifact /tmp/nextgen-site-new --report /tmp/nextgen-proof.json
       python -m pytest tests/test_release_evidence.py tests/test_stakeholder_rules.py

   The gate opens a private ephemeral loopback HTTP server and a read-only SQL session; it shuts down the server on exit. An unavailable database or failed route is a failure, never a skipped check. The gate does not download fresh sources or rewrite accepted outputs.
3. Read the run's **release-metric-evidence** artifact (short retention): commit, contract version, input hashes, expected/observed values by layer, mismatches and negative controls. Monetary tolerance for floating-point HTTP values is 0.000001, far below one penny. Only aggregate and already public synthetic account data are recorded.
4. A mismatch means investigate the *first* differing layer; don't change the expected values to silence CI. For a deliberate semantic or fixture change, review the input diff, business decision, contract, independent oracle, a counterexample and stakeholder guide in one PR. Do not reuse runtime metric helpers in the oracle.

**Boundaries:** The authority is the checked-in date-shifted, sampled UCI file, not an unseen original workbook; operational feeds are synthetic. This contract covers the named KPIs/scopes, not arbitrary custom data or every dashboard measure. Existing dbt constraints and the wider analytical audit complement rather than replace scope-specific independent evidence. Add a direct source witness for any additional metric before calling it independently certified.
