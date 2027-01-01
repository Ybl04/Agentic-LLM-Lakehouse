# KPI catalog

**Project:** Agentic LLM Lakehouse  
**Status:** Proposed definitions for profiling and team review — 2027-01-01  
**Companion:** [Business and platform requirements](requirements.md)

Business KPIs describe inference workloads and infrastructure operations. Engineering indicators describe our data platform. Source field availability does not guarantee metric semantics or comparability.

## 1. Common calculation rules

- Retain event time, ingestion time and source separately. Historical start_ms/end_ms/ttft_ms are documented timestamp/duration fields; validate epoch milliseconds for event timestamps. Live ts and grain_ms were observed; verify timestamp unit, UTC and bucket boundaries. Use half-open windows [start, end).
- Use deduplicated Silver records. Default reporting grain: source, subject (model/server/device/node where applicable), hour in UTC, with coverage, source scope and pipeline version.
- Null is missing, not zero. Include eligible, valid and missing/invalid counts. Apply finite-value and contract rules; do not silently clamp outliers.
- A zero denominator or no valid samples yields NULL. Declare quantile method and sample size; never average percentiles.
- Aggregate rates from denominators and means using valid weights. Distinguish observation-weighted from time-weighted measures; verify bucket duration and completeness before integration.
- Historical request timing is gateway-level for agentic workloads; engine telemetry is bucketed serving data. No direct joins across different periods or physical infrastructure identifiers. Model aliases, provider scope and timing boundaries must be validated before side-by-side comparison. Do not pool their values into a single KPI.

Status: **Documented** = historical raw field documented, processed Parquet name and semantics still to verify. **Observed** = field observed in a live API response, semantics still to verify. **Conditional** = depends on confirmed fields, weights or coverage.

## 2. Business KPIs

### Historical FreeInference Agentic Trace (AT)

Grain: individual gateway LLM request. Candidate key: (session_id, step) only if both are available and unique across nested subagent sessions and weekly files; confirm through profiling. Assign requests by start timestamp; group by model/provider code, optionally harness if available. The field paths below describe the published raw schema, not guaranteed flattened Parquet names.

| ID / KPI | Definition | Unit / use | Status |
|---|---|---|---|
| AT-01 Request volume | Count unique valid requests starting in window. | Requests/hour; demand | Documented, MVP |
| AT-02 Token volume | Sum valid nonnegative provider_tokens.prompt and provider_tokens.completion separately; report coverage for each. | Tokens/hour; workload | Documented, MVP |
| AT-03 P95 end-to-end request duration | P95 of (end_ms - start_ms) / 1000 for valid timestamp pairs; investigate invalid order. | Seconds; tail latency | Documented, MVP |
| AT-04 P95 TTFT | P95 of valid ttft_ms / 1000 for eligible streamed requests; distinguish missing/non-streamed, confirm producer timing. | Seconds; responsiveness | Documented, MVP |
| AT-05 Token cache reuse | 100 * sum(cached tokens) / sum(prompt tokens) on same valid records with positive prompt tokens; verify inclusion and meaning before use. | %; token-weighted reuse, not request hit rate | Conditional |
| AT-06 Requests per agent session | Count unique requests per valid session identity, then report mean and P95 across eligible sessions; use complete sessions or label partial windows. | Requests/session; workload complexity | Conditional, optional |

No historical physical device utilization, energy, HTTP error rate or financial inference cost is established. Agent tool activity is optional scope.

### Live FreeInference OpenInfra (FI)

Observed response arrays: gpu, sglang, cpu. Candidate keys within the tested response: (gpu_id, ts), (server_id, ts), (node_id, ts). Confirm global identity and stable grain across multiple polls, and add grain to keys if storing multiple grains.

| ID / KPI | Definition using observed JSON fields | Unit / use | Status |
|---|---|---|---|
| FI-01 GPU utilization | Mean valid gpu.utilization_pct in [0,100] per device/hour; observation-weighted initially. | %; compute activity | Observed, MVP |
| FI-02 GPU memory occupancy | Mean valid gpu.memory_pct in [0,100] per device/hour. Do not confuse with memory_util_pct (activity). | %; allocated/occupied memory semantics to confirm | Observed, MVP |
| FI-03 GPU power and temperature | Mean/max valid gpu.power_w and gpu.temperature_c separately; no energy estimate without verified time coverage and power semantics. | W and degrees C; operational conditions | Observed |
| FI-04 Serving queue pressure | Mean/max valid sglang.queued per deployment/hour; confirm bucket aggregation semantics; separately inspect running. | Requests, if confirmed; capacity | Observed, MVP |
| FI-05 Request rate | Mean sglang.req_per_min across complete equal-duration buckets; use time-weighted mean if unequal valid durations. Do not sum rates; counts estimated only if rate and represented duration confirmed. | Requests/min; demand | Observed |
| FI-06 Mean TTFT | Sum(ttft_avg_s * ttft_n) / sum(ttft_n), on valid matched buckets with positive verified sample counts. | Seconds; serving responsiveness | Conditional, MVP after weight validation |
| FI-07 Token demand and generation throughput | sglang.prompt_tokens_avg and generation_tokens_avg per bucket; aggregate only with correct request counts. Report gen_throughput separately after validating its unit. | Tokens/request; throughput unit pending | Conditional |
| FI-08 GPU low-compute/high-memory observation rate | 100 * count paired valid utilization_pct < 30 and memory_pct >= 80 / count paired valid observations. Illustrative configurable thresholds, not SLAs. | % of observations; investigate patterns, not evidence of waste | Conditional |
| FI-09 Serving end-to-end latency | sglang.e2e_latency_avg_s per bucket; hourly pooled mean only with correct latency sample counts (do not assume ttft_n applies). | Seconds | Observed |
| FI-10 HTTP error activity | sglang.http_error_per_min per bucket; use time weighting for rates. Error percentage only if matching total request denominator and status scope confirmed. | Errors/min | Observed |

CPU metrics deferred until actual array fields and units are profiled. cache_hit_rate is observed but not automatically equivalent to AT-05; establish its denominator and semantics first. P95 live latency cannot be recovered from averages alone.

**Proposed MVP:** AT-01/02/03/04 and FI-01/02/04, plus FI-06 after weight validation. Deliver at least three validated business indicators across both sources.

### Cross-source comparison policy

| Concept | Historical | Live | Rule |
|---|---|---|---|
| Demand | AT-01 actual request count | FI-05 sampled rate | Keep separate; comparable rates only with verified windows and workload scope. |
| TTFT | AT-04 request-level P95 (mean can also be computed) | FI-06 weighted mean | Do not compare mean with P95; do not assume gateway and engine timing boundaries are equivalent. |
| Tokens | AT-02 totals | FI-07 per-request averages/throughput | Harmonize only with matching denominators and scope. |
| Hardware | Not established | FI-01/02/03/08 | Live only. |

Different reporting periods are not evidence of performance improvement. No historical-to-live GPU correlation or pooled platform-wide SLA.

## 3. Data quality and pipeline observability

| ID | Metric | Definition / unit |
|---|---|---|
| DQ-01 | Missing rate | 100 * missing / eligible rows per field, before filtering; %. Track known unavailable periods separately. |
| DQ-02 | Invalid rate | 100 * non-null values violating confirmed rules / non-null eligible values; %. Track rule and count. |
| DQ-03 | Duplicate rate | 100 * excess rows beyond one per verified key / input rows; %. Distinguish identical replay, expected API overlap and differing values for the same key. |
| DQ-04 | Acceptance rate | 100 * accepted unique rows / input rows; %. Reconcile accepted, duplicate and quarantined data; separate nonfatal flags. |
| DQ-05 | Schema drift | Count added/removed fields and type changes per source version; classify approved vs unexpected. |
| OP-01 | Pipeline success rate | 100 * successful logical runs / terminal logical runs; %. Report retries separately. |
| OP-02 | Processing duration | End minus start per stage/run; seconds. |
| OP-03 | Throughput | Processed rows / stage wall time; rows/s; declare input or accepted count. |
| OP-04 | Live freshness | Ingestion time minus latest comparable source observation time; seconds. Track poll age separately. Historical archive uses manifest progress, not calendar staleness. |
| OP-05 | Incremental progress | New logical records, exact duplicates, revised keys and checkpoint movement per batch; reconcile manifest. |
| OP-06 | Resource consumption | CPU time (core-seconds) or consistent CPU utilization, peak memory (MiB), storage bytes and file count; document scope. |

## 4. Benchmark indicators

Use identical representative input snapshots/projections, hardware, resource limits and workloads except for the tested variable. Record versions, manifest, cache state and repeat count (propose three repetitions where feasible; median and variability). Verify result equivalence before comparing speed.

### B1 — Lakehouse performance

Compare Parquet, Delta and optimized Delta. Five operations: initial write, full read, filtered read, aggregation and incremental insert. Measure wall time, rows, storage bytes (including Delta logs), file count, CPU and peak memory. Record bytes/files scanned if available. Evaluate partitioning and compaction separately where appropriate. Keep engine constant where feasible; explicitly disclose writer/engine differences. Do not count synthetic records as real observations.

### B2 — Classical vs agent-assisted engineering

Use at least three labeled scenarios and predetermined scoring; include clean controls where possible.

| Scenario | Example successful outcome |
|---|---|
| Missing/invalid telemetry | Identify field, rule and correct count; propose treatment preserving null vs zero. |
| Duplicates or schema drift | Detect/classify replay, revised measurement or schema change; preserve raw data; propose safe resolution and verify. |
| Small files | Detect actual file issue; recommend permitted compaction; verify output equality and measure impact. |

### B3 — Context efficiency

Compare full metadata versus selected relevant schema/profile/sample context; same model, tools, tasks, limits and success criteria. Include selection overhead and disclose truncation.

| ID | Metric | Definition |
|---|---|---|
| BEN-01 | Task success rate | 100 * successful tasks / all evaluated tasks including timeouts; predetermined rubric. |
| BEN-02 | Detection quality | TP, FP, FN versus labeled truth; precision = TP/(TP+FP), recall = TP/(TP+FN); report denominators and verified corrections. |
| BEN-03 | Investigation time | End-to-end wall time including calls, retries and context selection. |
| BEN-04 | Human interventions | Count and duration if possible; distinguish required approvals from avoidable intervention. |
| BEN-05 | Resource usage | CPU, peak memory, storage and LLM device usage if measured; identical measurement scope. |
| BEN-06 | LLM consumption | Calls, input/output/total tokens including failures; classical baseline zero LLM calls if none. |
| BEN-07 | Cost per successful task | Cost of all attempts / successes; undefined if zero successes. Actual charges or explicitly modeled costs; report separately. |
| BEN-08 | Relative improvement | For lower-is-better: 100 * (baseline - candidate) / baseline; include absolute figures; undefined if baseline is zero. |

Local/open-weight models consume resources even if provider charges are zero. If monetary cost cannot be measured, report token and resource proxies with explicit limitations.

## 5. Validation checklist

- [ ] Confirm field paths, grain, keys, types, units, ranges, nullability and time basis in source contracts.
- [ ] Inspect sample coverage by week, day, model and provider, and by live server/node/GPU and API poll.
- [ ] Test null vs zero, invalid times/ranges, non-streamed/missing TTFT, zero denominators, overlap and revised buckets.
- [ ] Confirm meaning and weighting of token, cache, latency and rate metrics; keep incompatible KPIs separate.
- [ ] Validate Gold against hand-calculated fixtures; expose counts and coverage.
- [ ] Version KPI changes; freeze benchmark definitions before experiments.

**References:** [FreeInference Agentic Trace](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace), [OpenInfra documentation](https://doc.hybridinference.org/operator/openinfra).
