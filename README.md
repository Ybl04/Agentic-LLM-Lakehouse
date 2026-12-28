# Agentic LLM Lakehouse

Master 2 Big Data | Team: Youssef, Yassin, Abderrahman and Mustafa.

An observability Data Lakehouse for LLM inference and infrastructure telemetry. The project will ingest Chutes, Alibaba xMaaS and FreeInference data, build a classical PySpark/Delta baseline, and evaluate data quality and optimization agents against it. Sources are independent; do not infer causal relationships across them.

## Repository layout

- `src/lakehouse/`: shared, importable Python logic (ingestion, transformations, quality, agents and monitoring).
- `config/`: committed, non-secret defaults.
- `contracts/`: source schemas, grain, keys and validation rules.
- `dags/`: Airflow orchestration (added when ready); no business logic in DAGs.
- `tests/`: small deterministic automated tests.
- `benchmarks/`, `dashboards/`, `notebooks/`: experiments, serving and exploration.
- `docs/`: architecture decisions, data dictionaries and technical notes.
- `data/` (local, ignored): Bronze, Silver, Gold and quarantine; never commit raw traces.

## Development setup

Python 3.11 is the initial common runtime. uv manages Python dependencies; Docker Compose is the reference container environment. The first scaffold is deliberately dependency-free. Spark/Delta, Airflow, Ruff and Pytest will be introduced with their own tested dependency updates. The included smoke tests use Python's standard library.

### Docker (recommended shared environment)

Install Docker Desktop (Linux containers) or Docker Engine with Compose. Start Docker, then from the repository root:

```sh
docker compose config --quiet
docker compose build
docker compose run --rm dev
```

The last command runs the smoke tests. For an interactive terminal:

```sh
docker compose run --rm dev sh
```

Source files are mounted from the repository; edits appear immediately. The container environment is separate from the host virtual environment. Java/Spark and Airflow services are intentionally outside this first scaffold.

### Native Python (optional, fast edit/test loop)

Install uv using its [official instructions](https://docs.astral.sh/uv/getting-started/installation/). From the repository root:

```sh
uv sync --locked
```

Copy `.env.example` to `.env` (PowerShell: `Copy-Item .env.example .env`; Bash: `cp .env.example .env`), then:

```sh
uv run --locked --env-file .env python -m unittest discover -s tests -v
```

Use `uv add <dependency>` for runtime libraries and `uv add --dev <dependency>` for development tools. Commit both `pyproject.toml` and the generated `uv.lock` in the same PR. Use `uv sync --locked` to install exactly the committed lock. Rebuild the Docker image after dependency changes.

## Configuration

`config/defaults.toml` contains shared defaults (source endpoints, polling and storage location). `.env.example` documents optional local environment overrides; the real `.env` is ignored. The Python loader reads defaults and then the documented environment overrides. Run from the repository root. Docker supplies the same variables through Compose. Never commit credentials, personal data or source datasets.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the issue-to-PR workflow. This foundation does not yet ingest data or run a Lakehouse.
