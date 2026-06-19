# Governance Review Report

**Date**: 2026-06-18 12:45:30

_Dataset: benchmark_dataset.jsonl | Records: 874 | Content Hash: `401751e1ccb10f87693e6a1dd221cc2ffd257322b1d3147c5cded8fa7e2f770a`_

## Governance Scores

| Dimension | Score (0-10) | Weight | Weighted Score |
|-----------|-------------|--------|---------------|
| Reproducibility | 8/10 | 1.0 | 8/10 |
| Maintainability | 7/10 | 1.0 | 7/10 |
| Auditability | 9/10 | 1.0 | 9/10 |
| Lineage/Provenance | 8/10 | 1.0 | 8/10 |
| Operational Complexity | 7/10 | 1.0 | 7/10 |
| Bias/Fairness | 4/10 | 1.0 | 4/10 |

**Total Score**: 43/60 (71.7%)

## Dimension Justifications

### Reproducibility: 8/10

Fixed seeds (42) used in construct_dataset.py. pipeline_config.json present with all parameters. Score 8/10: deterministic ordering and selection.

### Maintainability: 7/10

Modular scripts in scripts/ directory with clear phase naming. Score 7/10: standalone scripts, no shared utility library.

### Auditability: 9/10

Every phase produces JSON summary and markdown report. run_manifest.json tracks record counts and content hashes per phase. verify.py performs 10 adversarial checks. Score 9/10: full lineage from raw data through benchmark.

### Lineage/Provenance: 8/10

874/874 records have complete source_trace with source_id (100%). All have dict-type source_trace with 6 fields. Score 8/10: strong provenance with traceable sources.

### Operational Complexity: 7/10

CPU-only pipeline, no external API dependencies, single command execution. Score 7/10: sentence-transformers requires ~2GB memory for embedding.

### Bias/Fairness: 4/10

Category imbalance: max=100, min=30, ratio=3.3x (documented data-limited stop for 3 categories). Underrepresented: workflow_orchestration(30); security_auth(72); performance_hallucination(72). Overrepresented: none. Score 4/10.

## Overall Verdict

**CONDITIONAL PASS** — Improvements recommended.

## Recommendations

- **Document data-limited categories**: The 3 categories below 100 records are a conscious data-limited stop decision. No synthetic padding needed.
- **Centralized config**: pipeline_config.json exists and is version-controlled.
- **run_manifest.json**: tracks record counts and hashes per phase.