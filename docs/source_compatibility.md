# Source compatibility: FreeInference Agentic Trace and OpenInfra

**Project:** Agentic LLM Lakehouse | **Phase:** 2 — Metric semantics and compatibility  
**Owner:** Yassin | **Branch:** docs/source-compatibility  
**Review date:** 2027-01-02 | **Status:** Documentation-based assessment; sample validation pending

## 1. Executive decision

Use both selected sources, but keep their measurements in separate Gold fact tables.

- **Agentic Trace** describes historical agent workloads: request latency, demand, token consumption, caching and session behavior.
- **FreeInference OpenInfra** describes the observed local inference infrastructure: engine throughput, queueing, GPU/CPU utilization, memory, power and KV-cache behavior.
- Both belong to the FreeInference observability ecosystem. They are complementary, not duplicate representations of the same requests. Common metric names do not establish common measurement populations.

**Compatibility verdict:** hourly summaries *within each source* are supported; side-by-side descriptive comparisons are possible with clearly labeled scope and date ranges. A request-level or same-hour cross-source join is not justified by the selected releases. A shared model dimension is possible only after confirming model identity.

This document establishes the semantic rules for the source contracts and proposed Gold design. No ingestion pipeline, final schema or dependency change is authorized by this assessment.

## 2. Provenance, grain and coverage

| Property | Agentic Trace | OpenInfra live API |
|---|---|---|
| Producer / origin | Harvard MaDSys FreeInference gateway workload release [A1, A2] | FreeInference local serving infrastructure telemetry [O1, O2] |
| Observed population | Released agent sessions reconstructed from gateway traffic, including routed external-provider requests | Monitored subset of local GPUs, hosts and inference deployments; metrics may include non-agent traffic |
| Access | Hugging Face, weekly Parquet tables | Public REST JSON history and dashboard snapshots |
| Documented date coverage | 2026-05-17 to 2026-09-05; 16 weeks, 1,186,582 requests in 12,002 sessions [A1] | Rolling recent history: 2h/1min, 24h/20min, 168h/1h; authenticated export up to 30 days [O1] |
| Primary fact grain | One released LLM request in weekly processed requests table | One deployment, GPU or host per sample/window |
| Time fields | start_ms, end_ms (epoch milliseconds) | ts (epoch milliseconds); grain_ms in history response |
| Entity identifiers | session_id and request identity to verify in Parquet; model, anonymized provider | server_id, gpu_id, node_id; deployment inventory identifies served model |
| Direct shared request key | None established | Dashboard requests are a rolling sample, without a documented stable gateway request ID |

The full FreeInference production workload and telemetry datasets discussed in [O2] are **not assumed to be identical to the released Agentic Trace or the selected rolling API**. Their availability and coverage would need independent verification.

### Time overlap assessment

On the review date (2027-01-02), the published historical trace ends several months before even the documented 30-day export horizon. The documented public history cannot retrieve the historical trace period. Actual timestamps and gap coverage will be checked against saved snapshots during profiling.

Do not create fictitious overlaps by joining on hour-of-day, week number, or shifting dates. Hour-of-day profiles can describe separate periods, but not paired events. A future matching archive, with provider/deployment identity and population coverage verified, could enable more meaningful temporal analysis.

## 3. Metric mapping

**Legend:** C = conceptually related, comparable only with explicit scope and compatible measurement definition; S = source-specific. No row marked C implies a currently valid cross-source fact join.

Agentic Trace names below describe the published logical request structure [A1, A2]. The actual flattened Parquet column names, types and nullability must come from Youssef's inspection. OpenInfra names come from the field reference [O1], not an independently profiled live payload.

| Metric | Agentic Trace — logical fields & units | OpenInfra — documented fields & units | Compatibility and limitations |
|---|---|---|---|
| Time to first token (TTFT) | ttft_ms, ms per request | sglang.ttft_avg_s, seconds per window; dashboard requests.ttft_s for sampled events | C: divide historical ms by 1,000. Gateway-recorded/upstream-reported timing may include buffering and routing; engine TTFT has a different observation boundary. Window counts required for a request-weighted hourly average. |
| End-to-end latency | (end_ms − start_ms)/1,000, seconds per request | e2e_latency_avg_s, seconds per window; sampled e2e_s | C: gateway elapsed time vs engine execution elapsed time. Select explicit population and timing boundary; no automatic equivalence. |
| P50/P95 latency or TTFT | Quantiles of valid individual request observations | Not reconstructible from interval means; sampled request quantiles possible only as explicitly labeled sample statistics | S for the history feed; never average interval percentiles or treat means as individual requests. |
| Input / prompt tokens | provider_tokens.prompt, provider-reported tokens per request | prefill_tps + cached_prefill_tps, tokens/s; prompt_tokens_avg, tokens/request; sampled input_len | C: historical request totals vs engine token-throughput estimates. Confirm whether prompt includes cache and validate tokenizers, denominator and interval. |
| Uncached prompt tokens | prompt − cached, conditional on inclusive prompt semantics and valid values | prefill_tps, tokens/s; uncached_prompt_tokens_avg; sampled uncached_len | C: compare only with confirmed inclusive input definitions and compatible population. |
| Cached prompt tokens | provider_tokens.cached, tokens per request | cached_prefill_tps, tokens/s; sampled cache_len | C: token reuse reported by different observers; rate integration required for interval totals. |
| Output tokens | provider_tokens.completion, tokens per request | gen_throughput, tokens/s; generation_tokens_avg; sampled output_len | C: aggregate volume vs decode activity. Confirm whether hidden/reasoning tokens and tokenizer accounting differ. |
| Requests completed | Count valid retained request rows by end_ms | req_per_min, completed requests/minute | C: historical retained-agent completion count vs local deployment estimated throughput; never equate to all gateway requests. |
| Requests arriving | Count retained requests by start_ms | No arrival-rate field established in history; running and queued are gauges | S: cannot substitute queue size for arrivals. |
| Cache-hit fraction | sum(cached)/sum(prompt) over valid paired token counts, if prompt includes cached | cache_hit_rate (0–1); alternatively matched cached/total input rates after confirming semantics | C: denominator and window must match; raw cache_hit_rate is not assumed to be a token-weighted fraction. |
| KV-cache occupancy | No equivalent | token_usage = used_tokens/max_tokens (0–1) | S: memory capacity usage is not token consumption or cache-hit fraction. |
| Queue depth / active requests | No equivalent engine gauge | queued, running, instantaneous counts | S: retain time averages/extrema; do not sum gauge observations as requests processed. |
| Queue / prefill / inter-token latency | Cannot reliably isolate engine phases from total elapsed time and TTFT | queue_avg_s, prefill_avg_s, tpot_avg_s; sampled queue_s, prefill_s, tpot_s | S: engine metrics; TPOT is seconds per output token, distinct from total latency. |
| GPU utilization, power, CPU, memory | Not present | gpu.utilization_pct, power_w, memory_pct, memory_util_pct; cpu.cpu_util_pct | S: infrastructure only. No per-request hardware/energy attribution from Agentic Trace. |
| Errors, finish reasons, tool outcomes | finish_reason and tool outcome have application-specific semantics | http_error_per_min, retracts | S: tool outcome is not HTTP status. Gateway errors not inferred from local-engine failures. |

A role-level tokenizer count (role_tokens) is a different measurement from provider_tokens. The release's tiktoken-derived blocks can be used to explore prefix reuse, but are not proof of actual provider cache hits. Block identifiers are weekly-local [A1].

## 4. Normalization and hourly aggregation policy

### 4.1 Shared conventions

- Convert epoch milliseconds to UTC timestamps. Define hourly buckets as half-open intervals [hour, hour + 1h). Store timezone and interval bounds explicitly.
- Normalize durations to seconds; store ratios on [0, 1]; convert to % only in presentation. Do not confuse *_pct (0–100) with fractions.
- Retain the original raw fields, units, source, population, grain and collection timestamp. A null means unavailable, not zero.
- Flag negative durations/tokens/rates, out-of-range ratios and unmatched timestamps. Check TTFT <= request elapsed duration where measurement boundaries are comparable; investigate exceptions rather than silently clipping.
- Track observed period, sample count, valid count, missingness, suspected revisions and coverage; distinguish observed zero activity from missing telemetry.

### 4.2 Agentic Trace hourly workload

Choose **completion hour** (end_ms) for requests completed, latency distributions and token volumes. Maintain a separate arrival-based metric (start_ms) for incoming workload. A long request crossing an hour is assigned once to its completion hour, not split arbitrarily.

For each (hour_utc, model, provider), and any higher-level aggregation:
- Completed requests = number of valid, deduplicated retained request rows with a usable end_ms.
- Average TTFT = sum(valid ttft_ms / 1000) / count(valid TTFT); average elapsed duration similarly.
- P50/P95 = quantiles of individual valid measurements. Compute again from raw requests when rolling up, or use an explicitly mergeable quantile sketch.
- Input/output/cached totals = sum corresponding valid provider counts. Include per-metric valid counts. Never replace a missing cached count with zero.
- Cache fraction = sum(cached) / sum(prompt) on the **same** valid paired rows, provided inclusive prompt accounting is confirmed for that provider. Exclude zero denominator; return null if the aggregate denominator is zero. Avoid an unweighted average of request cache ratios.
- Completion rates in requests/hour describe the released dataset, not all requests served by FreeInference. Token totals assigned to completion hour are not a measurement of actual moment-by-moment GPU processing.

### 4.3 OpenInfra hourly engine and device observations

Use a single selected history resolution; do not add overlapping results from multiple endpoints or repeated polls. For a sample window with confirmed boundaries and duration d_i in seconds:

| Hourly KPI | Aggregation rule |
|---|---|
| Completed requests (estimate) | sum(req_per_min_i × d_i / 60) |
| Uncached / cached prompt / generated tokens (estimate) | sum(respective tokens_per_second_i × d_i) |
| Time-average queue depth or utilization | sum(value_i × d_i) / sum(d_i), using valid observed windows |
| Request-weighted mean TTFT / E2E | sum(interval_mean_i × valid_metric_request_count_i) / sum(valid_metric_request_count_i), only if exact metric-specific counts are available |
| Engine TTFT/E2E time-weighted interval mean | sum(interval_mean_i × d_i) / sum(d_i); label explicitly as time-weighted, not mean per request |
| Token-weighted cache fraction (conditional) | sum(cached_prefill_tps_i × d_i) / sum((cached_prefill_tps_i + prefill_tps_i) × d_i), with matched valid intervals and confirmed rate semantics |
| GPU electricity (estimate, kWh) | sum(power_w_i × d_i) / 3,600,000 per GPU |
| KV-cache occupancy | At a timestamp, fleet occupancy = sum(used_tokens) / sum(max_tokens) over supported deployments with non-overlapping capacity; otherwise expose per deployment. Time-average only where well-defined. |

These integrations require that a rate/power represents the corresponding window (or a declared sampling approximation), not simply that it has a timestamp. Ask Mustafa to determine window alignment and whether the API values are already rolled up. For boundary-crossing intervals, clip by overlap if the interval-mean assumption is supported. Do not carry forward across outages.

For example, a time-weighted 60-minute average of 1-minute TTFT means is **not** necessarily the request-level average. Two equal-length intervals with mean TTFT of 2 s for 2 valid requests and 0.5 s for 100 valid requests have time mean 1.25 s but request mean (2×2 + 0.5×100)/102 ≈ 0.529 s. This is an illustrative example, not observed data.

req_per_min is a completion rate, not a proven count of TTFT observations. It must not be used by default as the weighting denominator for latency means. If the upstream counters cannot establish valid metric-specific weights, keep the time-window average and its label, not a fictitious request mean. P95 cannot be recovered from the history aggregates.

The dashboard's served values cover sliding windows; do not sum successive snapshots. The requests array is a rolling non-exhaustive sample; use for examples or separately labeled sample metrics, not complete volumes or a deduplicated full request fact.

### 4.4 Coverage and identity

Use a coverage field based on valid, non-overlapping observed duration divided by expected duration; add distinct valid buckets and active deployment/GPU counts. Fleet coverage should reflect expected entity-time and known deployment changes; do not imply complete monitoring of the FreeInference fleet.

OpenInfra's documented keys are (server_id, ts), (gpu_id, ts) and (node_id, ts) for their respective histories. Verify uniqueness within each grain, overlap between API responses and revision behavior. Store grain_ms; choose a canonical resolution before aggregating. Avoid double-counting GPU energy across deployments, including shared devices.

## 5. Model-name and provider compatibility

Historical model identifies the model requested at the gateway; provider is anonymized. OpenInfra history sglang.name is a deployment label (not a model ID). Dashboard sglang.id corresponds to server_id and sglang.model_name identifies the served model; engine is a separate field. Capture the inventory and collection timestamp, retain historical mappings and use an as-of relationship. Do not attach current model inventory to all historical deployment rows.

**Documentation evidence:** the released example has model glm-5.1 and provider B. The OpenInfra field reference illustrates model_name deepseek-v4-flash, and the FreeInference paper reports monitoring a GLM-5.3-Flash deployment. None of these examples establishes an exhaustive shared model intersection, a mapping from provider B to a local deployment, or equality of model variants. Actual overlap is **not yet verified**.

Model matching procedure:
1. Enumerate distinct historical model strings and counts per provider, week and model.
2. Enumerate live served model strings plus server_id, engine, node_id, snapshot timestamp and known time validity.
3. Compare exact raw names. Optionally generate candidates using trimmed, case-folded names; review differences and confirm aliases, versions, variants and revisions before canonicalizing.
4. Report historical-only, live-only, exact matches, normalized candidates and ambiguous/unmapped names. Retain original strings. A matching name is not proof of matching provider, model weights, workload or time.
5. Record model/provider mapping evidence, if any. Do not map anonymized external providers to engine names without authoritative linkage.

A shared model dimension is optional, **not** a bridge between historical requests and live engine samples. Current valid cross-source comparisons are descriptive only, with distinct population/date labels.

## 6. Evidence and reproducible follow-up

### 6.1 Verified documentation example

The dataset README [A1] presents the following example request, which is sufficient to demonstrate unit conversion (not representative of all records).

| Logical field | Documented example |
|---|---:|
| model / provider | glm-5.1 / B |
| start_ms | 1778977459236 |
| end_ms | 1778977468828 |
| ttft_ms | 7889 |
| provider_tokens.prompt | 52731 |
| provider_tokens.completion | 230 |
| provider_tokens.cached | 1280 |

Converted start = 2026-05-17 00:24:19.236 UTC, end = 00:24:28.828 UTC; elapsed = 9.592 s; TTFT = 7.889 s. If prompt includes cached input, cache fraction = 1280 / 52731 ≈ 2.43%, and uncached input = 51451 tokens. These are calculations from the published example, not a downloaded sample or measured hourly aggregate. The request belongs to completion hour 2026-05-17 00:00 UTC.

### 6.2 Local sample validation (pending teammate data)

Keep data files under ignored data/ paths. Use Youssef's two weekly Parquet samples and Mustafa's saved overlapping JSON plus corresponding dashboard inventory. No production ingestion or dependency lockfile changes in this phase.

First inspect the actual physical schemas (temporary DuckDB; replace the illustrative path with the real local file):

~~~bash
uv run --with duckdb python -c "import duckdb; print(duckdb.sql(\"DESCRIBE SELECT * FROM read_parquet('data/historical/week1/requests.parquet')\").fetchall())"
~~~

Inspect each week separately before unioning. After confirming/aliasing the physical request fields and deduplicating valid rows, run a query of this form (canonical column names below are proposed, not claims about the raw Parquet schema):

~~~sql
SET TimeZone = 'UTC';
SELECT date_trunc('hour', to_timestamp(end_ms / 1000.0)) AS hour_utc,
       model, provider,
       count(*) AS completed_requests,
       count(*) FILTER (WHERE ttft_ms >= 0) AS valid_ttft_n,
       avg(ttft_ms / 1000.0) FILTER (WHERE ttft_ms >= 0) AS mean_ttft_s,
       quantile_cont(ttft_ms / 1000.0, 0.95)
           FILTER (WHERE ttft_ms >= 0) AS p95_ttft_s,
       count(*) FILTER (WHERE start_ms <= end_ms) AS valid_elapsed_n,
       avg((end_ms - start_ms) / 1000.0)
           FILTER (WHERE start_ms <= end_ms) AS mean_elapsed_s
FROM canonical_agentic_requests
WHERE end_ms IS NOT NULL
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3;
~~~

Canonical input must already enforce valid timestamp range, unique request keys and any provider-specific TTFT policy. Future contract fields should include valid prompt/completion/cache counts and per-provider cache inclusion semantics. Report min/max timestamp, null counts, duplicate counts and invalid ranges separately rather than suppressing them.

Exact model intersection check after producing two **local CSV exports** with a column named model (historical requested model; live served model from dashboard sglang.model_name). Run this standard-library script from repository root; change paths to the actual aggregate exports:

~~~python
import csv
from pathlib import Path

def models(path):
    with Path(path).open(encoding="utf-8", newline="") as file:
        return {row["model"] for row in csv.DictReader(file)
                if row["model"] and row["model"].strip()}

historical = models("data/profiles/historical_models.csv")
live = models("data/profiles/live_models.csv")
print("exact overlap:", sorted(historical & live))
print("historical only:", sorted(historical - live))
print("live only:", sorted(live - historical))
print("normalized candidates:",
      sorted((a, b) for a in historical for b in live
             if a != b and a.strip().casefold() == b.strip().casefold()))
~~~

For live data, validate that every history ts is interpreted consistently, and compare unique keys across overlapping snapshots, including grain_ms. Inspect actual engine identity and model_name, gaps, metric ranges, revisions and JSON nulls. Confirm rate-window and cache-hit semantics before estimating interval totals. For each sample, preserve URL, collection UTC, size/checksum, actual min/max timestamps, observed distinct models, detailed field mapping, valid counts and relevant aggregate results; share these summaries, not raw traces.

| Validation item | Current result |
|---|---|
| Historical logical fields, coverage and request grain | Supported by release documentation [A1, A2] |
| Live endpoints, metric semantics, entity keys, units | Supported by published field reference [O1], verified by authors on 2026-09-19 |
| Scope/provider relationship | Supported by FreeInference papers [A2, O2]; no provider-to-server linkage established |
| Physical Parquet schema and actual two-week profile | Pending Youssef |
| Live raw JSON schema, cadence, overlap, revised observations | Pending Mustafa |
| Full exact/canonical model overlap | Pending both exports |
| Cache denominator and metric-specific weights | Pending confirmation from profiling / upstream documentation |
| Same-period overlap | Not supported by documented release and rolling history horizons as of review date |

No private/live sample profiling is claimed here. The documentation and example were reviewed, but no actual Parquet or saved JSON snapshots from the teammates were available for this assessment. Query templates are follow-up instructions, not measured results.

## 7. Proposed Gold design and valid business use

Keep distinct facts. The table names, keys and reporting structure below are **recommendations** for the next team design meeting, not finalized contracts.

| Proposed fact | Grain | Key indicators |
|---|---|---|
| gold.agentic_workload_hourly | Completion hour UTC × requested model × anonymized provider | Retained request count, TTFT/E2E average and P95, input/output/cache tokens, cache ratio when valid, coverage |
| gold.openinfra_engine_hourly | Hour UTC × server_id (served model and engine from verified as-of inventory) | Estimated completed requests and token throughput, time-weighted latency/queue measures, cache occupancy/hit metrics, valid coverage |
| gold.openinfra_gpu_hourly | Hour UTC × gpu_id | Average utilization, VRAM occupancy, power and estimated energy, coverage |
| gold.openinfra_host_hourly | Hour UTC × node_id | CPU and host memory utilization, observed coverage |

Use OpenInfra inventory to relate engines and GPUs via node_id plus gpu_indexes/gpu_index, with validity windows. A node may host multiple engines and GPUs; joining node_id alone can multiply observations or misattribute utilization. Analyze infrastructure metrics on their own grain or via verified deployment associations and avoid double-counting.

Suggested reporting:

1. **Historical agent workloads:** peak demand, model/provider distribution, request latency and P95, token volume, cache behavior and separately session/tool behavior.
2. **Live infrastructure operations:** queue pressure, serving throughput, engine latency window means, GPU/CPU utilization, memory and power with freshness and coverage.
3. **Descriptive comparison:** side-by-side scoped metric panels on their own dates, optionally filtered by verified model identity. No causal comparison, per-request cost/energy, combined request count, or aligned correlation between non-overlapping historical and live measurements.
4. **Future valid correlation:** obtain genuinely overlapping local infrastructure and workload measurements, demonstrate matching models/providers/population and time semantics, and aggregate each fact to the appropriate shared grain. Even temporal correlation would not prove per-request attribution.

## 8. Handoff and review checklist

### Youssef — historical profiling

- Confirm actual Parquet names (flattened token fields, timing, model, provider, identity), key stability and nullability across both weeks.
- Report distinct model/provider values, coverage, deduplication, TTFT/duration checks and token-pair validity.
- Confirm provider accounting for inclusive prompt and cached tokens; do not substitute tiktoken role counts.

### Mustafa — OpenInfra profiling

- Confirm actual history and dashboard payloads, timestamps/window bounds, grain_ms, revision behavior and allowed polling.
- Provide served model inventory, server_id and GPU mapping, time validity, range/null checks and observations on window alignment.
- Confirm request denominator for latency averages and cache_hit_rate, whether rate estimates are integrable, and whether any metric-specific counts or matched cumulative counters are available.

### Team approval

- [x] Document provenance, units, semantic mapping, weighting rules and limitations.
- [x] Identify defensible source-specific and hourly KPIs.
- [x] Propose a design that preserves the distinction between workload and local telemetry.
- [ ] Validate physical schemas and observed results against both teammate samples.
- [ ] Record model-name intersection and unresolved alias/provider mappings.
- [ ] Confirm cache denominator, rate windows and latency weighting; otherwise retain source-specific labels.
- [ ] Review Gold grain and scope; confirm the instructor accepts two related but distinct data sources. Open a follow-up issue for unresolved terms and archive access if needed.

**Recommendation for the meeting:** approve the separate-fact approach now; do not claim complete metric equivalence. Complete sample-based checks before marking the compatibility issue done. If a same-period analysis is compulsory, ask the FreeInference data maintainers whether an appropriate historical OpenInfra archive is accessible.

## References (primary sources, reviewed 2027-01-02)

- **[A1]** Harvard MaDSys — [FreeInference Agentic Trace dataset README](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/blob/main/README.md). Release statistics, logical request structure, processed Parquet layout, tokenizer and weekly-session caveats.
- **[A2]** [From Requests to Sessions: A Large-Scale Characterization of Human-Driven Agentic Workloads](https://arxiv.org/html/2612.11778v1), Section 3. Workload collection, upstream-reported timing and reconstruction methodology.
- **[O1]** FreeInference — [GPU and serving telemetry field reference](https://data.freeinference.org/schemas/gpu-telemetry.md). Endpoint windows, field definitions, units, keys and snapshot inventory. [OpenInfra dashboard](https://openinfra.freeinference.org).
- **[O2]** [FreeInference: Serving Agents, with Agents, for Free](https://arxiv.org/html/2612.43282v1), Sections 3 and 5.1. Hybrid provider routing and local infrastructure measurement population.

Project assignment: Phase 2 Team Action Plan, pp. 1–2.
