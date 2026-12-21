# From source fixture to tested mart

**Inputs.** Identify the lane first. Core retail starts with the [canonical CSV](../data/canonical/online_retail_uci_sample.csv) and [sample loader](../scripts/loadsampledata.py). Additional feeds start with the [registry](../fivetran_simulator/source_registry.yml), the files it names in [sources](../data/sources/), and the [registered loader](../scripts/load_registered_sources.py). For SQL, start at the affected [staging model](models/staging/), not the dashboard.

**Process.** Follow the declared grain, source key and target into the [schema declarations](models/schema/schema.yml). Trace the model's actual dbt references through [intermediate models](models/intermediate/) or directly into [marts](models/marts/); not every source uses the intermediate layer. Choose the appropriate [snapshot](snapshots/) only for changes involving history. Keep fixture inputs distinct from generated warehouse relations.

**Outputs.** Change the smallest affected source contract, loader, model or [data test](tests/) in place. The warehouse run produces relations in the configured database. A SQL edit or an existing relation alone does not establish that the new model ran.

**Check.** For a registry change run `python -m pytest tests/test_registered_sources.py` from the repository root. Use a disposable PostgreSQL target for the [CI build sequence](../.github/workflows/quality.yml), which provisions schemas, loads both lanes, then runs dbt models, snapshots and tests. Inspect fresh local dbt results in `dbtproject/target/run_results.json` immediately after the relevant invocation (later invocations can replace it), or inspect that CI step. Keep the target directory out of the patch.
