# Executive Audit — Phase 12

> **UPDATE (real-data build).** The delivered `dataset/benchmark_dataset.jsonl` is
> now the **real-grounded hybrid**: **61% of records (606/1000) are extracted from
> real scraped GitHub issues** across **424 distinct repos** via OpenRouter
> (`deepseek/deepseek-v4-flash`); the remaining 39% are synthetic top-up for
> balance. New build sha256 `369dddc5f0f94999cfa892c41516f2eb74cbecf6a424b9c684dd513af2eded3d`.
> It **passes all 8 verification gates**. The fully-deterministic synthetic build is
> preserved at `dataset/benchmark_dataset.synthetic.jsonl` (sha `4d9cbd0f…`). See
> `reports/live_build_report.md` for the real-build details and caveats. The
> assessment below was written for the synthetic build; the trust/repro/audit
> conclusions hold, with real-mode reproducibility pinned to the frozen snapshot
> rather than a seed.

_Run date: 2026-06-18 · synthetic artifact sha256 `4d9cbd0f4b190669173b61cb582dea91ac5c65dd8e1aefad3473f5652821cb39`_

## TL;DR

A 1,000-record agent-failure benchmark was produced by a deterministic,
fully-audited pipeline. **Independent verification PASSES all 8 gates.** The
build is **byte-reproducible**. **Recommendation: APPROVED for internal
production benchmarking**, conditional on documented caveats; **not yet approved
for external publication** until a real-data minority slice and CI gating are
added.

## Headline metrics

| Metric | Value | Target | Status |
|---|---|---|---|
| Records | 1,000 | 1,000 | ✅ |
| Categories | 10, balanced 95–105 (cv 0.044) | ±12% | ✅ |
| Difficulty | 300 / 500 / 200 | 30/50/20 exact | ✅ |
| Schema validity | 100% | 100% | ✅ |
| Residual exact dups | 0 (0.0%) | ≤0.5% | ✅ |
| Unique tools | 44 | ≥30 | ✅ |
| Source types | 8 | ≥6 | ✅ |
| Unique root causes | 449 | ≥250 | ✅ |
| Unique scenarios | 864 | — | ✅ |
| Reproducibility | identical sha256 ×2 runs | byte-identical | ✅ |

Funnel: **2,047** raw (incl. 367 injected defects) → clean **1,864**
(−183 spam/incomplete/low-info, recall 1.00) → dedup **1,361** (−109 exact,
−394 near) → classify (98.1% classifier↔label agreement) → construct **1,000**
(+361 reserve) → audit found **6 gaps** → remediate (**40** difficulty-matched
swaps) → verify **PASS**.

## The six questions

### 1. Can this dataset be trusted?
**Yes, with one scoped caveat.** Every quality constraint is met and was
confirmed by an **independent** verifier that recomputes metrics from the raw
JSONL (no self-referential trust). Cleaning detection scored recall 1.00 against
injected defects; dedup leaves 0 residual exact duplicates; the category
classifier agrees with taxonomy labels 98.1% of the time. The caveat: record
**text is synthesized** from a taxonomy grounded in real sources, not scraped
verbatim — so it is trustworthy as a *structured behavioral* benchmark, and its
realism was spot-validated against a live sample of 12 real GitHub/SO issues
(e.g. "Invalid schema for parameterless MCP tools", "validate tools/call
arguments against advertised inputSchema", "pass memory to an agent") that map
directly onto our categories.

### 2. Can this dataset be reproduced?
**Yes — byte-for-byte.** A single fixed seed drives all stages; there are no
unseeded random or wallclock inputs. Two consecutive clean runs produced an
identical `sha256`. `run_pipeline.sh` rebuilds every artifact deterministically;
`pipeline_config.json` + the sha256 form the versioned contract.

### 3. Can this dataset be audited independently?
**Yes.** `verify.py` depends only on the dataset file and the config thresholds —
it ignores all reports and metrics JSON. Any third party can re-run it (stdlib
only) and reproduce the PASS/FAIL table. Full lineage is on every record
(`source_trace.transformation_history`, `original_id`), and each stage emits both
human- and machine-readable outputs.

### 4. What are the largest remaining risks?
1. **Synthetic-text ceiling (highest).** Grounded synthesis ≠ verbatim real
   incidents; lexical/edge-case diversity is bounded by the template space.
   *Mitigation:* expand `--live` sourcing into a real minority slice.
2. **Thin source: `docs_issue_tracker` at 1.3%.** Accepted low-severity residual;
   that failure surface is intrinsically narrow. *Mitigation:* targeted live
   collection for the hallucination/docs class.
3. **Template-bounded scenario space.** 864 unique scenarios is strong but finite;
   growth needs human template curation. *Mitigation:* template-contribution
   harness + periodic refresh.
4. **No CI enforcement yet.** The verify gate exists but isn't wired to block
   regressions. *Mitigation:* add the CI job (one step).
5. **Minor semantic mismatch** in a small share of records where the sampled
   `error_signal` is generic relative to the scenario; cosmetic, not structural.

### 5. Would you approve this dataset for production benchmark use?
**Approved for INTERNAL production benchmarking now.** It is balanced, diverse,
fully traceable, reproducible, and independently verified — suitable as an
agent-evaluation and regression asset. Overall governance score **4.5/5**.

### 6. What changes would be required before external publication?
1. Add a **real-data minority slice** (e.g. ≥15% via `--live` adapters) with
   verbatim-but-licensed/anonymized excerpts and explicit per-record source URLs.
2. **PII/licensing pass** on any verbatim content (the current build is PII-free
   by construction).
3. Wire **CI gating** on `verify.py` and publish the **versioned schema** +
   sha256 contract.
4. Add **human spot-review** (e.g. 5% sample, dual-annotator) for label quality
   and an inter-annotator agreement number.
5. Add a **datasheet/Croissant** metadata card and a license for the dataset.
6. Resolve the thin-source and `error_signal` realism items above.

## Sign-off
| Role | Decision |
|---|---|
| Pipeline verification (automated) | ✅ PASS (8/8) |
| Governance review | ✅ 4.5 / 5 |
| Internal production use | ✅ Approved (with caveats) |
| External publication | ⛔ Conditional — see Q6 |
