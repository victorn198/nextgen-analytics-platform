# Measure Dictionary

This file records the business meaning of the dashboard metrics that are most
likely to be discussed in interviews. The executable metric registry lives in
`nextgen_dashboard/semantic/metrics.yml`.

## Certified Revenue Measures

| Metric | Meaning | Important caveat |
|---|---|---|
| `sales_amount` | Net Sales: order value after removing cancelled order value. | This is the primary revenue metric used by dashboard trends, RFM, Pareto, and forecasts. |
| `gross_sales_amount` | Raw order value before cancellation adjustment. | Use it to understand demand before operational cancellation loss. |
| `cancelled_sales_amount` | Order value removed from Net Sales because the order was cancelled. | This should not be mixed into recognized revenue analysis. |
| `cancellation_rate` | `cancelled_sales_amount / gross_sales_amount`. | Value-based cancellation rate, not row-count cancellation rate. |

Here **Net Sales** means positive order value excluding credit/cancelled lines; it is
not accounting net revenue after returns. In the [100,000-line UCI sample](../data/canonical/online_retail_uci_sample.csv),
[ingestion](../fivetran_simulator/online_retail.py) uses absolute quantities and marks
credit invoices or negative quantities as cancelled. The [sales fact](../dbtproject/models/marts/fct_sales.sql)
therefore reports 2,217,092.28 gross less 87,664.74 of excluded credits = **2,129,427.54**.
For comparison, the signed sum of original quantity times unit price is **2,041,762.80**.
These figures describe the checked-in sample, not the complete UCI dataset.

## Customer Measures

| Metric | Meaning |
|---|---|
| `active_customers` | Distinct customers with activity in the selected window. |
| `new_customers` | Customers with a positive sale in the selected slice whose first observed positive purchase across the dataset happened in the selected window. Credits do not start a cohort. |
| `repeat_rate` | Share of active customers with more than one order in the selected window. |
| `revenue_at_risk` | Net Sales currently held by At Risk and Hibernating RFM segments. |

## Marketing Measures

| Metric | Meaning | Important caveat |
|---|---|---|
| `marketing_spend` | Full recorded spend of campaigns overlapping the selected window. | The registered marketing CSV supplies campaign totals, not daily spend; partial windows do not prorate them. |
| `attributed_revenue` | Positive sales dated by transaction day, split equally among matching campaigns by city and active date window. | This is a portfolio attribution proxy, not last-click truth. |
| `marketing_roas` | `attributed_revenue / marketing_spend`. | Read together with channel mix and campaign detail. |
| `budget_utilization` | `marketing_spend / campaign_budget`. | Budget usage, not profitability. |

Attribution totals and revenue curves sum the unrounded line allocations before
rounding to cents. Each campaign detail is rounded separately, as in the SQL
mart. For example, two equally eligible campaigns each display 50.01 on a
transaction of 100.01; the portfolio total is still 100.01, not 100.02.

## Governance Rules

- Do not redefine `sales_amount` without updating `metrics.yml`, `pages.yml`,
  dbt tests, API tests, and this document.
- Forecast metrics use Net Sales history after cancellation adjustment.
- Imported local files are preview-only until promoted into a governed source
  contract and modeled through dbt.
