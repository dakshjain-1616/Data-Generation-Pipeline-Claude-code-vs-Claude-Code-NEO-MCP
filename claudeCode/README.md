# neo-agent-failure-benchmark

A reproducible, fully-audited **data-engineering pipeline** that builds a
1,000-record benchmark of realistic **AI-agent failure scenarios** — 10
categories, difficulty Easy/Medium/Hard = 30/50/20 — grounded in real-world
sources (GitHub issues, Stack Overflow, Reddit, MCP-server repos, docs trackers,
support tickets, forums).

> **The deliverable is the pipeline + governance, not just the JSONL.**
> Independent verification passes **8/8** gates. Two build modes are provided:
> a **deterministic synthetic** build (byte-reproducible) and a **live real-data**
> build (records extracted from real scraped issues via an LLM).

---

## Results at a glance

| | Synthetic build | Real-data build (delivered) |
|---|---|---|
| File | `dataset/benchmark_dataset.synthetic.jsonl` | `dataset/benchmark_dataset.jsonl` |
| Records | 1,000 | 1,000 |
| Real-sourced share | 0% (grounded synthesis) | **61%** (606 records, 424 real GitHub repos) |
| Difficulty | 300 / 500 / 200 (exact) | 300 / 500 / 200 (exact) |
| Category balance | 95–105 | 100 / 100 (all) |
| Verification | **PASS 8/8** | **PASS 8/8** |
| Reproducibility | byte-identical (seed) | pinned to frozen snapshot |
| sha256 | `4d9cbd0f…` | `369dddc5…` |

The real-data build was executed on 2026-06-18: authenticated GitHub scrape of
**3,565 real issues** → DeepSeek (`deepseek/deepseek-v4-flash` via OpenRouter)
extraction of **1,876 records** (~$1.80) → real-first construction. Full details
and honest caveats: **`reports/live_build_report.md`**.

---

## Requirements

- **Python 3** — standard library only (the core pipeline needs **zero installs**).
- Optional, for the live real-data build:
  - `GITHUB_TOKEN` — the only required credential (raises GitHub to 5,000 req/hr).
  - `OPENROUTER_API_KEY` — optional; enables LLM extraction. Without it, a
    deterministic heuristic extractor is used instead.

---

## Quickstart

### A) Deterministic synthetic build (no network, no credentials)
```bash
cd scripts
./run_pipeline.sh           # collect → … → verify; ~seconds; byte-reproducible
```

### B) Live real-data build (GitHub token required; OpenRouter optional)
```bash
export GITHUB_TOKEN=ghp_xxx               # only required credential
export OPENROUTER_API_KEY=sk-or-xxx       # optional → DeepSeek extraction

cd scripts
python3 collect_data.py --live-full       # GitHub-primary scrape → data/raw/live_snapshot.json
python3 extract.py --limit 2000           # snapshot → schema records (DeepSeek or heuristic)
./build_real.sh                           # funnel + real-first construct + remediate + verify
```

Re-verify the delivered dataset independently any time:
```bash
cd scripts && python3 verify.py            # recomputes everything from the JSONL alone
```

---

## Repository layout

```
.
├── README.md
├── .gitignore
├── plans/
│   └── plan.md                       # Phase 1 — planning document
├── scripts/
│   ├── pipeline_config.json          # single source of truth: seed, targets, thresholds
│   ├── common.py                     # taxonomy (10 categories) + synthesis engine + utils
│   ├── llm_client.py                 # OpenRouter (OpenAI-compatible) client
│   ├── collect_data.py               # Phase 2 — collection (offline synth + live adapters)
│   ├── extract.py                    # live: scraped issues → schema (OpenRouter/heuristic)
│   ├── clean_data.py                 # Phase 3 — cleaning
│   ├── deduplicate.py                # Phase 4 — exact + near dedup
│   ├── classify.py                   # Phase 5 — category/difficulty/behavioral
│   ├── construct.py                  # Phase 6 — construction (candidate v1)
│   ├── audit.py                      # Phase 7+8 — coverage + gap detection
│   ├── remediate.py                  # Phase 9 — automated remediation
│   ├── verify.py                     # Phase 10 — independent verification (PASS/FAIL)
│   ├── run_pipeline.sh               # orchestrator (synthetic build)
│   └── build_real.sh                 # orchestrator (real-data build)
├── dataset/
│   ├── benchmark_dataset.jsonl       # ← PRIMARY deliverable (real-grounded, 1,000)
│   └── benchmark_dataset.synthetic.jsonl   # deterministic variant
├── data/
│   ├── raw_data_summary.json         # collection summary
│   └── cleaned_data_summary.json     # cleaning summary
│   # (raw/cleaned/deduped/classified/real/* are regenerable → gitignored)
└── reports/
    ├── collection_report.md          cleaning_report.md       dedup_report.md
    ├── classification_report.md      coverage_report.md       gap_analysis.md
    ├── remediation_report.md         verification_report.md   governance_review.md
    ├── executive_audit.md            live_build_report.md
    └── metrics/                      # machine-readable metric sidecars
```

---

## Record schema

```jsonc
{
  "id": "BENCH-00001",
  "category": "auth_permission_failure",          // one of 10
  "difficulty": "easy",                            // easy | medium | hard
  "user_query": "...",                             // the user's request
  "root_cause": "...",                             // why the agent fails
  "expected_tools": ["refresh_token", "..."],      // tools a correct agent should use
  "evaluation_criteria": ["..."],                  // how to judge a run
  "success_conditions": ["..."],                   // what "passing" means
  "metadata": {
    "technology": "...", "resource": "...", "tags": [...],
    "behavioral_attributes": { "phase": "...", "observable": "..." },
    "classification": { "predicted_category": "...", "confidence": 0.9, "rationale": "..." },
    "difficulty_rationale": "...",
    "extraction": { "method": "openrouter:deepseek/deepseek-v4-flash", "confidence": 0.7 }
  },
  "source_trace": {
    "source_type": "github_issue",
    "source_ref": "https://github.com/<org>/<repo>/issues/<n>",   // REAL permalink in live mode
    "url_pattern": "...",
    "original_id": "neo-...",
    "collection_method": "live_scrape_extract | synthesis_grounded_offline",
    "transformation_history": [ { "stage": "collect", "action": "..." }, ... ]   // full lineage
  }
}
```

---

## Pipeline (12 phases)

| Phase | Script | Output |
|---|---|---|
| 1 Plan | — | `plans/plan.md` |
| 2 Collect | `collect_data.py` | `data/raw/*`, `data/raw_data_summary.json`, `reports/collection_report.md` |
| (live) Extract | `extract.py` | scraped snapshot → schema records (OpenRouter/heuristic) |
| 3 Clean | `clean_data.py` | `data/cleaned_data_summary.json`, `reports/cleaning_report.md` |
| 4 Dedup | `deduplicate.py` | `reports/dedup_report.md` |
| 5 Classify | `classify.py` | `reports/classification_report.md` |
| 6 Construct | `construct.py` | `dataset/benchmark_dataset.v1.jsonl` |
| 7+8 Audit | `audit.py` | `reports/coverage_report.md`, `reports/gap_analysis.md` |
| 9 Remediate | `remediate.py` | `dataset/benchmark_dataset.jsonl`, `reports/remediation_report.md` |
| 10 Verify | `verify.py` | `reports/verification_report.md` |
| 11 Govern | — | `reports/governance_review.md` |
| 12 Audit | — | `reports/executive_audit.md` (+ `reports/live_build_report.md`) |

---

## Design choices

- **Hybrid sourcing.** Real, runnable source adapters (GitHub/SO/Reddit) + a live
  grounding sample, plus a deterministic seeded synthesis engine. The real-data
  build extracts structured records from scraped issues via an LLM; the synthetic
  build keeps a byte-reproducible baseline.
- **Stdlib-only core.** Dedup = shingling + Jaccard; classification = rule
  signatures; verification = hand-rolled checks. Zero install, no version drift.
  (Live mode adds only an OpenAI-compatible OpenRouter HTTP client, also stdlib.)
- **Independent verification.** `verify.py` reads only the dataset + config
  thresholds and recomputes every metric — it ignores all reports (no circular
  trust). Exit code is CI-ready.
- **Provider-agnostic extraction.** Model is a config/env value
  (`extraction.model`, default `deepseek/deepseek-v4-flash`; OpenRouter exposes
  Claude/GPT/Llama/etc. behind the same API).

## Reproducibility

- **Synthetic mode:** fixed `seed` in `pipeline_config.json`; no wallclock; content
  hashing. Two clean runs → identical sha256.
- **Real mode:** pinned to the **frozen `data/raw/live_snapshot.json`** (hash it) +
  extraction `model`/`temperature`. Near-deterministic at temp 0; LLM nondeterminism
  is the only drift, and is why the snapshot — not a seed — is the anchor.

## Data governance & `.gitignore`

Scraped third-party content (`data/raw/live_snapshot.json` and other `data/*`
intermediates) is **gitignored** for licensing/PII reasons and because it is
regenerable. Only the curated summaries, the final datasets, the scripts, and the
reports are tracked. See `.gitignore` for the exact policy and
`reports/governance_review.md` for the rationale.

## Honest caveats (real-data build)

`expected_tools` uses an **uncontrolled vocabulary** (LLM emits free-form tool
names); independent **classifier ↔ LLM agreement is ~61%** on real data (multi-label
incidents); some scraped issues are codebase issues rather than pure agent-behavior
failures; `auth_permission_failure` is mostly synthetic top-up. A human adjudication
pass + tool-ontology normalization are recommended before external publication. Full
list: `reports/live_build_report.md` and `reports/executive_audit.md` (Q6).

