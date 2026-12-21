# Run NextGen locally

The [public tour](https://victorn198.github.io/nextgen-analytics-platform/) lets you compare two synthetic accounts from a frozen warehouse sample and browse four captured views without installing anything. To query PostgreSQL, filter the dashboard or try the Action Board, run the full project below.

**Use a disposable demo database.** The commands reload the retail sample and registered fixtures and rebuild the warehouse models. Do not point them at a production database or a shared schema.

## Windows: one command after cloning

Install Git and Python 3.11, start Docker Desktop with Compose, then run in PowerShell:

```powershell
git clone https://github.com/victorn198/nextgen-analytics-platform.git
cd nextgen-analytics-platform
.\scripts\run-demo.ps1
```

The [launcher](scripts/run-demo.ps1) creates the environment, starts PostgreSQL, loads both sets of sources, runs dbt and serves the dashboard on port 8601. It requires Docker even if PostgreSQL is already installed. If you want to use native PostgreSQL, use the manual route instead.

## Linux/macOS: manual setup

Use Git, Python 3.11 (the [CI](.github/workflows/quality.yml) version), and either Docker Compose or a disposable PostgreSQL 16 database with the `psql` client. Run these commands in one Bash session.

```bash
git clone https://github.com/victorn198/nextgen-analytics-platform.git
cd nextgen-analytics-platform
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools
python -m pip install -r requirements.txt -c constraints.txt
cp -n .env.example .env
cp -n dbtproject/profiles.yml.example dbtproject/profiles.yml
export DBT_PROFILES_DIR="$PWD/dbtproject"
```

**Start the database (pick one).**

- **Compose:** run `docker compose up -d`. Check `docker compose ps`; wait for PostgreSQL to report healthy. On first boot the [compose file](docker-compose.yml) initializes the database and runs the schema setup.
- **Native PostgreSQL:** create a separate empty demo database and a role allowed to create schemas in it. Export `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB` in this shell with your local connection values. Keep the same values in your ignored `.env`. Leave `DATABASE_URL` empty unless it identifies that same database. Initialize it with:

```bash
PGPASSWORD="$POSTGRES_PASSWORD" psql -v ON_ERROR_STOP=1 \
  -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" -f scripts/setup_postgres.sql
```

**Load the two source groups and build the warehouse.** Both loads matter: the retail sample alone does not provide the billing or support data for Account Health.

```bash
python scripts/loadsampledata.py --mode full_refresh
python scripts/load_registered_sources.py
(
  set -e
  cd dbtproject
  dbt debug
  dbt deps
  dbt run --full-refresh
  dbt snapshot
  dbt test
)
```

Stop on any loader or dbt failure; the dashboard starting is not proof that a mart built. After the tests pass:

```bash
python -m uvicorn nextgen_dashboard.backend.main:app --host 127.0.0.1 --port 8601
```

Open [Account Health](http://127.0.0.1:8601/?open=account_health&maximize=account_health) and [API health](http://127.0.0.1:8601/api/health). Verify the database-backed watchlist against the [worked SQL example](docs/ACCOUNT_HEALTH_CASE_STUDY.md#worked-example-a-tie-on-score). For further checks, follow the [quality workflow](.github/workflows/quality.yml).

Press Ctrl+C to stop the API. If you used Compose, `docker compose stop` stops the local database without removing its volume.

**Optional monitoring objects.** These are not required for the Account Health walkthrough. To inspect operational quality in the demo database, apply the [audit tables](scripts/setup_data_quality_audit.sql), [quality alerts](scripts/setup_data_quality_alerting.sql) and [monitoring views](scripts/setup_operational_monitoring_views.sql) in that order with the same `psql -f` connection used for schema setup.
