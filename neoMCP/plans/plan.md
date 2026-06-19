# NeoMCP Pipeline Rewrite — Fixing the 8 Systemic Problems

## Goal

Rebuild the benchmark-dataset pipeline from root causes up, producing a dataset where 1000 records are all real-world, deduplicated, content-grounded, correctly typed, and independently verified — with all reports computed from the data, not templated.

## Research Summary

- Current dataset has 585 real records + 415 synthetics; synthetics are padding with templated content
- 100 duplicate IDs, 260 duplicate user_queries, 16 unique root_causes across 1000 records
- Sources: 4 HuggingFace datasets (github issues, stackoverflow, reddit-qa, multilingual bug reports)
- Off-topic sources include r/AskOldPeople (40 records), r/AskDocs, r/AskAnAmerican, r/NoStupidQuestions
- Non-English untranslated bug reports retained
- No GPU available; 2.6GB free RAM; CPU-only pipeline
- sentence-transformers for near-dedup will be possible with all-MiniLM-L6-v2 (~80MB) but slower

## Approach

1. **Collect MORE real data** (increase per-source caps from 300 to 1000 to get enough real content)
2. **Strip synthetics** — discard all records with `original_id: null` or `original_dataset: "remediation_generated"`
3. **Relevance gate** at collection — filter off-topic subreddits, non-English content, non-technical Q&A
4. **Exact + near dedup** — remove all duplicates (0 duplicate IDs, 0 duplicate queries, near-dupes ≥0.85 removed)
5. **Content-based classification** — derive category, difficulty, root_cause, expected_tools from actual content
6. **Build to 1000** from real records only; if insufficient, collect more; cap synthetics at 0
7. **Provenance schema** — unified typed `source_trace` across all records + globally-unique IDs
8. **Adversarial verify** — actively tries to break the dataset; blocks success on FAIL
9. **Feedback loop** — verify -> remediate -> re-verify until PASS or documented stop
10. **Reports = computed** — every number from code reading dataset/benchmark_dataset.jsonl in same run

## Subtasks

1. **Expand data collection**: Increase max_records per source from 300 to 1000; add relevance gate (drop off-topic subreddits, non-English, non-technical); add typed source_trace schema; capture "before" content hash. Output: expanded raw_records.jsonl + hash

2. **Strip synthetic padding and merge real records**: Load current benchmark_dataset.jsonl, keep only records with real provenance (source_trace is dict with original_id != null OR source_trace is a string pointing to a real source). Merge with newly collected records. Output: merged_real_records.jsonl + count

3. **Content relevance gate + dedup**: Filter out off-topic content (non-software-failure, personal advice, non-technical). Run exact dedup (SHA-256). Run near-dedup (sentence-transformers, 0.85 threshold). Verify 0 duplicate IDs, 0 duplicate queries. Output: deduped_real_records.jsonl

4. **Content-based classification**: Derive category, difficulty, root_cause, expected_tools from each record's ACTUAL content (not per-category templates). Aim for root_cause diversity >> 16. Output: classified_records.jsonl + classification_summary.json

5. **Dataset construction**: Select 1000 records with 100/category, 30/50/20 difficulty ±2%. If real data insufficient, report finding and collect more. Assign globally-unique sequential IDs. Enforce single typed source_trace schema. Output: dataset/benchmark_dataset.jsonl

6. **Adversarial verify + feedback loop**: Rewrite verify.py to check: duplicate IDs, duplicate queries (exact + near), type-consistent source_trace, difficulty within ±2%, null provenance, synthetic content, field types (not just presence). Must FAIL on any defect. Loop: if FAIL → remediate with real data → re-verify → until PASS. Output: PASS or documented stop

7. **Pipeline config + run manifest**: Create pipeline_config.json (seeds, thresholds, source list, sample sizes, package versions). Create run_manifest.json (input/output row counts, content hashes per phase). Capture ALL "before" snapshots before mutating. Output: pipeline_config.json, run_manifest.json

8. **Regenerate all reports from computed data**: Rewrite every report script to read only dataset/benchmark_dataset.jsonl, compute metrics inline, render report from those metrics. Add provenance line (record count + content hash). Reports: dedup, remediation, classification, coverage, gap, governance, executive, cleaning, collection, construction, verification. Output: 11 reports + audit.py

9. **Append Resolution to FUNDAMENTAL_PROBLEMS.md**: Map each of the 8 problems to what changed and before/after numbers. Output: Updated FUNDAMENTAL_PROBLEMS.md

## Deliverables
| File | Description |
|------|-------------|
| dataset/benchmark_dataset.jsonl | Final 1000-record dataset (0 synthetics, 0 duplicates, ±2% difficulty, 100/cat, typed provenance) |
| pipeline_config.json | All seeds, thresholds, sources, sample sizes, package versions |
| run_manifest.json | Input/output row counts and content hashes per phase |
| scripts/verify.py | Adversarial verifier — checks types, duplicates, near-dupes, difficulty, provenance |
| scripts/collect_data.py | Updated with relevance gate + typed source_trace |
| scripts/clean_data.py | Updated with non-English detection, relevance filtering |
| scripts/deduplicate.py | Updated with correct reporting |
| scripts/classify.py | Content-based classification |
| scripts/construct_dataset.py | Real-data-only construction |
| scripts/remediate.py | Real-data feedback loop |
| scripts/audit.py | Computed-from-data reports |
| reports/*.md | All 11 reports regenerated from computed metrics |
| FUNDAMENTAL_PROBLEMS.md | Appended with ## Resolution section |

## Evaluation Criteria
- **0 duplicate IDs** in benchmark_dataset.jsonl
- **0 duplicate user_query** (exact match) in benchmark_dataset.jsonl
- **0 near-duplicate pairs** (cosine ≥0.85) remaining
- **0 synthetic records** (`original_dataset = "remediation_generated"`) in final dataset
- **Difficulty split within ±2% of 30/50/20**
- **100 ±2 records per category**
- **source_trace is one typed schema across ALL records** (dict with fields, not a bare string)
- **Unique ID is globally unique** across all records
- **root_cause diversity >> 16 unique values** (target > 40)
- **Every report number computed from dataset/benchmark_dataset.jsonl** — no hand-written numbers
- **verify.py reports ALL PASS** — no FAIL gates
- **pipeline_config.json + run_manifest.json exist** with before-snapshots

## Notes
- No GPU available. CPU-only. sentence-transformers all-MiniLM-L6-v2 used for near-dedup.
- If real data insufficient after max collection, report as documented limitation — do NOT synthesize.
- All scripts run from project venv at /home/azureuser/dataGenpipeline/neoMCP/venv/