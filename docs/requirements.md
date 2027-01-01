# Business and platform requirements

**Project:** Agentic LLM Inference and Infrastructure Observability Lakehouse  
**Status:** Source selection agreed in principle; profiling and engine validation pending — 2027-01-01  
**Companion:** [KPI catalog](kpi_catalog.md)

## 1. Problem and objectives

AI platform teams need reliable indicators of inference demand, latency, token usage, service capacity and infrastructure utilization. Gateway request histories and engine/device telemetry have different granularity, coverage and measurement boundaries.

**Business question:** How can a data lakehouse transform historical inference workloads and continuously collected infrastructure telemetry into trustworthy operational indicators for performance monitoring, workload analysis and capacity planning?

**Research question:** When does agent-assisted data engineering improve quality, reliability or efficiency over a conventional platform, and at what execution and resource cost?

Build a reproducible classical baseline first, then compare quality and optimization agents. A classical approach outperforming an agent is a valid scientific result.

## 2. Stakeholders and decisions

These are representative roles, not an actual client.

| Stakeholder | Decision or need | KPI groups |
|---|---|---|
| AI platform engineer | Understand request demand, token load, latency and cache reuse by model. | AT-*, FI-05/06/07 |
| Infrastructure engineer | Identify high utilization, memory occupancy and resource pressure. | FI-01/02/03/04 |
| SRE / operations engineer | Investigate queue pressure, service degradation and telemetry gaps. | FI-*, OP-* |
| Data engineer | Verify ingestion correctness, contracts, recovery and efficiency. | DQ-*, OP-* |
| Engineering / FinOps lead | Assess performance, quality and resource/cost trade-offs. | BEN-* |

## 3. Data scope and feasibility

| Source | Format and grain | Coverage and scale | Status |
|---|---|---|---|
| FreeInference Agentic Trace (Harvard MaDSys) | Published weekly Parquet tables: requests, sessions and tool calls. Request-level gateway traces for coding/assistant agents. | 2026-05-17 to 2026-09-05; 16 weeks, 1,186,582 requests, 12,002 sessions, 1,213,347 tool calls. Repository size includes multiple representations; do not add them as unique data. | Public CC BY 4.0 dataset and Parquet file listing confirmed. Local representative download, flat schema, keys and cross-week profiling pending. |
| FreeInference OpenInfra | REST JSON: sglang (server/time), gpu (device/time), cpu (node/time). | Rolling history; one-minute buckets requested for a two-hour sample. Coverage depends on source retention, cadence and availability. | Successful PowerShell request; observed root generated_at, grain_ms, gpu, sglang, cpu. Candidate keys unique within that response only. Multi-poll validation pending. |

Historical dataset: https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace  
Research artifact: https://github.com/HarvardMadSys/freeinference_agentic_trace  
REST: https://freeinference.org/public-openinfra/history?hours=2&grain=60  
OpenInfra documentation: https://doc.hybridinference.org/operator/openinfra

### Source semantics and safeguards

- Historical trace covers a subset of gateway workloads, potentially including external providers. It is not an archive of the live GPU/CPU series. Providers are anonymized; local deployment identifiers and overlap with live engine names are not established.
- Preserve source, grain, observation timestamps, ingestion timestamps, provenance and scope. Normalize confirmed timestamps to UTC. Do not directly join historical requests with device telemetry by timestamp/model or infer causality; only harmonize indicators where definitions, cohorts and measurement boundaries are compatible. Retain separate source-specific Gold marts.
- API candidate keys: (server_id, ts), (gpu_id, ts), (node_id, ts). Test nulls, uniqueness across responses, node/server identity stability, overlapping and revised buckets. Use node_id in the serving key if server_id is not globally unique. Confirm whether grain must be part of keys if multiple bucket sizes are stored.
- API endpoint migrated from legacy openinfra.freeinference.org. Verify public access policy, permitted polling, documented history/limits, actual grain and retention before configuring production cadence. No SLAs assumed. Start with 30-minute polling of a two-hour window, fixed grain=60; adjust after experiments and provider guidance. Overlap supports recovery, not exact-once delivery.
- Historicals and API are different datasets, collection mechanisms and formats from the same ecosystem. The statement requires two different sources but does not explicitly require different organizations; confirm instructor acceptance. Chutes remains a fallback if this interpretation is rejected or the selected archive fails. Alibaba is out of MVP scope.
- Retain CC BY attribution; confirm OpenInfra reuse/redistribution conditions. Do not commit raw traces or user-level records to Git. No unsupported cost, error rate, SLA or claims of waste.
- Larger OpenInfra/OpenData research archives are not assumed available. Do not block implementation waiting for them.

### Selected volume and hardware budget

| Stage | Input target | Purpose |
|---|---|---|
| Initial profiling | Start with the 22 MB requests file (May 17–23); add the 391 MB requests file (July 12–18) for cross-week checks; 3+ overlapping API snapshots | Schema, keys, validity, model and time coverage. Choose files based on actual metadata; a full weekly file can be larger. |
| Integration | 0.5–2 GB of selected original inputs; 24–48 h live observation | End-to-end/recovery tests and realistic samples. |
| Benchmark | Several increasing real-data subsets, up to available distinct historical Parquet inputs and hardware budget | Reproducible performance curves; optionally labeled synthetic scale tests only if useful. |

Targets, not measured results or university minimums. Reference laptop: 16 GB RAM, RTX 3050 4 GB VRAM, ~200 GB free disk. Record compressed bytes, rows, columns and observed working-set size. Allow room for Bronze, Delta copies, logs, temporary spill, containers and benchmark outputs. Avoid downloading duplicate representations of the same records.

## 4. Functional requirements

| ID | Requirement | Acceptance evidence |
|---|---|---|
| FR-01 | Two distinct datasets, two actual formats and a REST source. | Real samples, source definitions, terms, reproducible access and instructor confirmation if needed. |
| FR-02 | First load of selected scope, automated incremental file progression and periodic API collection. | Initial and subsequent runs; durable file manifest and API checkpoint; replay labeled. |
| FR-03 | Immutable Bronze data with source, acquisition time, batch ID, file identity/URI, checksum and provenance. | Original files/responses retrievable; retry cannot silently overwrite history. |
| FR-04 | Source-specific Silver open-format tables: normalize, validate, deduplicate and flag/quarantine bad data. | Contracts define grain, keys, types, nullability, units and time basis; counts reconcile. |
| FR-05 | Recoverable, idempotent processing. | Retry/replay leaves logical Silver/Gold state unchanged for identical input; deterministic treatment of revised telemetry; checkpoint advances after durable success. |
| FR-06 | Gold analytics with at least three validated business KPIs. | Independent fixture calculations and dashboard with source, scope, period, units and coverage. |
| FR-07 | Automated baseline orchestration (Airflow proposed) and run metrics. | Reproducible schedule, retry, failure visibility, durations and record counts. |
| FR-08 | Demonstrate open table format capabilities. | Creation, inserts/updates, schema evolution, time travel, version history, partitioning and compaction if available; compare Delta, Iceberg, Hudi and Paimon. |
| FR-09 | Tool-using Data Quality Agent. | Observes, plans, calls allowed tools, verifies findings, logs evidence and proposes correction/quarantine. |
| FR-10 | Tool-using Data Optimization Agent. | Inspects table/query metadata, identifies inefficiencies, proposes a bounded optimization and verifies impact. |
| FR-11 | Two optimization strategies and three prescribed benchmarks. | Proposed partitioning and compaction; B1–B3 comparable results, correctness and trade-offs. |
| FR-12 | Reproducible deployment and at least three functional domain tests. | Teammate reproduces execution; idempotency, interruption/recovery and schema evolution tests pass. |

## 5. Non-functional requirements

| ID | Requirement | Verification |
|---|---|---|
| NFR-01 | Reproducibility: Python 3.11, uv lock, Docker Compose, documented versions/config. | Reproduce on teammate machine; record source manifest, hardware/config, seeds. |
| NFR-02 | Scalable, bounded resource usage. | Wall time, rows/s, CPU, peak memory, disk and file count for selected workload sizes. |
| NFR-03 | Reliability and integrity. | Durable checkpoints, bounded retries, failure injection and reconciliation; preserve missingness. |
| NFR-04 | Governance and traceability. | Source, data version/run, time basis, contracts, transformation version and terms. |
| NFR-05 | Observability. | Structured logs, run status/duration, quality counts, freshness and resource metrics. |
| NFR-06 | Security and agent controls. | No secrets/raw traces in Git; least-privilege tools, allowlisted SQL/paths, approval for writes, budgets, stop conditions and audit logs. |
| NFR-07 | Maintainability and collaboration. | Reusable logic outside DAGs, small reviewed PRs, tests, documented interfaces, no speculative dependencies. |
| NFR-08 | Cost accountability and fair experiments. | Separate actual charges from estimates/resource proxies. |

Set thresholds, retries and timeouts from profiling; no arbitrary production SLA.

## 6. Proposed architecture and technology decision gate

Python ingestion -> immutable Bronze JSON/Parquet -> Silver and Gold open-format tables -> dashboard. Airflow is proposed for scheduled baseline orchestration. Agents use controlled tools over the same platform.

- **Processing:** DuckDB is the preferred lightweight profiling engine and baseline candidate; Spark remains an alternative, not an academic requirement (statement section 4.2 lists DuckDB and Spark as engine examples). Choose after a small proof of concept, not based on a fixed GB threshold.
- **Open table format:** Delta Lake candidate; DuckDB SQL for transformations and reads, delta-rs (Python package deltalake) for transactional operations. Verify compatible pinned versions, local writes, merge/update, schema evolution, time travel, partitioning, compaction and DuckDB reads. Do not bypass Delta metadata by directly scanning its underlying Parquet files. Fall back to PySpark + Delta if any core operation is blocked or resource tests justify it.
- **Storage:** Local filesystem initially; MinIO/cloud optional later. Avoid introducing multiple engines, Kafka, monitoring servers or other services without a measured need.
- **Reproducibility:** uv and Docker remain the shared foundation. Add only selected dependencies in a reviewed PR; keep architecture decision in docs/architecture.md or an ADR.

References: https://duckdb.org/docs/stable/extensions/delta ; https://delta-io.github.io/delta-rs/latest/usage/writing/

Out of scope: full duplicate corpus ingestion, local LLM telemetry generation, streaming infrastructure without evidence, cross-period causal analysis, destructive autonomous actions and guaranteed production SLAs.

## 7. Prescribed evaluation

| Benchmark | Required comparison | Evidence |
|---|---|---|
| B1 | Parquet vs Delta vs optimized Delta | Same engine where practical, input projection, workloads and limits: write, full read, filtered read, aggregation, incremental insert; time, storage, file count, CPU and peak memory. Disclose writer differences and measure correctness. |
| B2 | Classical rules vs agent-assisted approach | At least three identical labeled scenarios: missing/invalid telemetry, duplicated/revised records or schema drift, small files. Success, detections/corrections, human interventions, time, resources and cost per successful task. |
| B3 | Full metadata vs selective relevant context | Same model, tools, tasks and limits; compare success, tokens, latency and cost. |

Two optimization strategies (partitioning and compaction proposed), three functional tests, two complementary agents and at least three business KPIs.

Deliverables: functional platform/demo; repository with pipeline/agent code, tests, config, deployment and reproducible benchmarks; compact CSV/JSON benchmark results; scientific report 12–20 pages with at least five scientific references plus official docs; presentation 10–15 slides. Statement mentions both three and four weeks; confirm actual deadline.

## 8. Profiling and design exit checklist

- [ ] Historical: select original weekly files; record URLs, revision/checksums, sizes, schemas and row counts. Verify request/session keys, timestamp semantics, coverage, token definitions and cross-week differences.
- [ ] Live: save real JSON snapshots over multiple polls; compare schemas, candidate keys, observed bucket cadence, nulls, overlap, revisions and arrival lag; document API access and terms.
- [ ] Team: issue versioned contracts for historical requests and three telemetry arrays; document optional session/tool tables if used. Distinguish observed facts, producer guarantees and proposed validation rules.
- [ ] Team: validate the core KPI definitions; establish source-specific Silver facts, Gold grain and coverage.
- [ ] Team: complete DuckDB + delta-rs proof of concept and agree final engine/OTF choice in a reviewed ADR; confirm source interpretation with instructor.

**Academic reference:** Prof. Amine El Haddadi, Projet — Agentic Data Engineering, sections 3–7 and 10–13.
