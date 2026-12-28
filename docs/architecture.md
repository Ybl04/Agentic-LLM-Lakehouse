# Architecture decisions (initial)

- **Monorepo:** all components share contracts, configuration and testing. Keep reusable logic under src/lakehouse; DAGs orchestrate it.
- **Python 3.11 + uv:** common runtime with a committed lockfile. Add libraries in component PRs, avoid speculative dependencies.
- **Docker Compose:** shared reference for service integration and reproducibility; uv also supports native editing and tests. Add Java/Spark and Airflow after confirming their compatible versions and local resource budget. Separate process environments for Airflow and Spark if dependency constraints differ.
- **Config:** committed TOML defaults, explicit environment overrides. Secrets only in local environment or GitHub secrets. Keep raw data and generated outputs outside Git.
- **Incremental delivery:** classical ingest/transform/quality baseline, then agents, then comparative benchmarks. Partitioning, compaction and schema evolution are evaluated rather than assumed beneficial.

External sources are independent and must preserve their origin, grain, units and time semantics. Source access still needs end-to-end verification. The initial scaffold does not assert that endpoints are reachable.
