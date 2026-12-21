# Trace a dashboard change from definition to page

**Inputs.** Begin with the [metric dictionary](../docs/MEASURE_DICTIONARY.md), [metric declarations](semantic/metrics.yml) and [page declarations](semantic/pages.yml). Locate the affected handler in [the API entry point](backend/main.py) and follow its imports. For warehouse vs fallback behavior use [the data source](backend/data_source.py); for an upstream discrepancy return to the [warehouse contract](../dbtproject/CONTEXT.md).

**Process.** Trace one value from its definition through the handler to the affected [frontend](frontend/). Confirm the display and date/filter behavior against the same input. A proposed semantic change is not an approved change: use the existing [review rules](../docs/AI_AGENT_SECURITY.md). Keep the [static tour](../docs/agent-context/public-tour.md) separate from the live API.

**Outputs.** Keep executable definitions in the semantic files, presentation in its existing frontend, and behavior expectations in the [API tests](../tests/test_nextgen_dashboard_api.py) or [component tests](../tests/test_dashboard_analytics_components.py). Do not add a parallel metric list here.

**Check.** From the root run `python -m pytest tests/test_nextgen_dashboard_api.py tests/test_dashboard_analytics_components.py` and `node --check nextgen_dashboard/frontend/app.js`. For semantic or performance changes also run the metric audit and route benchmark as specified in the [quality workflow](../.github/workflows/quality.yml). Record which checks actually ran, and which data mode was exercised, in the change review.
