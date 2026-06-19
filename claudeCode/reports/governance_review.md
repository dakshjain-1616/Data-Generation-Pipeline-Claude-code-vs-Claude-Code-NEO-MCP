# Governance Review — Phase 11

> **UPDATE (real-data build).** Delivered `benchmark_dataset.jsonl` is now the
> **real-grounded hybrid** (61% real, DeepSeek-extracted from 424 real GitHub repos;
> sha `369dddc5…`), passing all 8 gates. Synthetic build preserved at
> `benchmark_dataset.synthetic.jsonl` (sha `4d9cbd0f…`). The scores below were set
> for the synthetic build; for the real build, **Reproducibility** is pinned to the
> frozen `live_snapshot.json` + extraction model (near-deterministic at temp 0, not
> byte-identical), and **Coverage Quality** rises on realism but takes new caveats
> (uncontrolled `expected_tools` vocabulary; 61% classifier agreement). See
> `reports/live_build_report.md`.

_Run date: 2026-06-18 · synthetic build sha256: `4d9cbd0f4b190669173b61cb582dea91ac5c65dd8e1aefad3473f5652821cb39`_

Reviews the dataset as if it were entering production as a benchmark asset.
Scores are 1–5 (5 = production-grade). Each score cites concrete evidence.

## Scorecard

| Dimension | Score | Summary |
|---|---|---|
| Reproducibility | **5 / 5** | Byte-identical across runs at fixed seed |
| Auditability | **5 / 5** | Independent verifier; all metrics recomputed from raw |
| Traceability | **5 / 5** | Per-record lineage + source trace on 100% of records |
| Maintainability | **4 / 5** | Stdlib-only, config-driven; corpus templates need human curation to grow |
| Coverage Quality | **4 / 5** | Balanced + diverse; one thin source; synthetic text ceiling |
| Operational Readiness | **4 / 5** | One-command build; no CI/schema-registry/monitoring yet |
| **Overall** | **4.5 / 5** | Approvable for internal production with documented caveats |

## Reproducibility — 5/5
- `seed=42` in `scripts/pipeline_config.json`; each stage derives a deterministic
  sub-seed. No `Date.now()`/`random()` without seeding; `run_date` is config-fixed.
- **Evidence:** two consecutive clean runs produced identical
  `sha256 = 4d9cbd0f…`. Re-running `run_pipeline.sh` regenerates every artifact.
- Dependency surface is the Python **stdlib only** — no version drift from
  third-party libraries.

## Auditability — 5/5
- Phase 10 (`verify.py`) re-reads **only** `dataset/benchmark_dataset.jsonl` and
  recomputes schema/dup/balance/diversity from scratch against config thresholds;
  it reads **no** precomputed report or metrics file (no circular trust).
- **Evidence:** verification PASS on all 8 checks; counts independently match the
  coverage/remediation reports.
- Every stage emits a machine-readable metrics JSON under `reports/metrics/`
  alongside its human-readable `.md`.

## Traceability — 5/5
- Every record carries `source_trace.transformation_history` with one entry per
  pipeline stage (collect → clean → dedup → classify → construct → remediate),
  plus `source_type`, `url_pattern`, `original_id`, and a classification rationale.
- **Evidence:** schema check confirms 100% of records have non-empty
  `transformation_history` and an `original_id`; dedup records reference their
  representative id; remediation swaps are logged with from/to category.

## Maintainability — 4/5
- Single source of config (`pipeline_config.json`); taxonomy + synthesis isolated
  in `common.py`; each phase is an independent, re-runnable script with a CLI.
- Stdlib-only ⇒ trivial to stand up anywhere with Python 3.
- **Gap:** growing coverage means human-curating new templates in `common.py`
  (the `TEMPLATES` dict). There is no template-contribution test harness yet, and
  the keyword classifier signatures are hand-maintained.

## Coverage Quality — 4/5
- 10 categories balanced to **95–105** (cv 0.044); difficulty **exact** 300/500/200;
  **44** unique tools (entropy 5.16 bits); **20** technologies; **449** unique
  root causes; **864** unique scenarios; **8** source types (entropy 2.72 bits).
- **Gap 1:** `docs_issue_tracker` is **1.3%** of records (accepted low-severity
  residual — that failure surface is intrinsically narrow).
- **Gap 2 (ceiling):** record text is *synthesized* (grounded), not verbatim real
  data. This caps realism vs a fully-scraped set and is the main quality caveat.

## Operational Readiness — 4/5
- One-command reproducible build (`run_pipeline.sh`), deterministic, ~seconds to
  run, with a PASS/FAIL gate.
- **Gaps for full production:** no CI job wiring the verify gate to block merges;
  no published schema in a registry; no drift monitoring across versions; live
  adapters need token/secret management for at-scale collection.

## Lineage & Operational Complexity
- **Lineage:** raw → cleaned → deduped → classified → v1 → final, each persisted
  to disk; canonical `BENCH-xxxxx` ids map back to `source_trace.original_id`.
- **Complexity:** low. 8 short scripts + 1 shared module, stdlib-only, linear DAG,
  single config. No infra dependencies.

## Conditions for production sign-off
1. Wire `verify.py` into CI as a blocking gate (exit code already supports this).
2. Publish `pipeline_config.json` + dataset sha256 as the versioned contract.
3. Track the synthetic-text caveat as an accepted, documented limitation; plan a
   `--live`-sourced minority slice for external publication (see executive audit).
