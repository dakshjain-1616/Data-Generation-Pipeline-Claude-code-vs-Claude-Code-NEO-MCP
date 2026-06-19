# Dataset Construction Report

**Date**: 2026-06-18 12:00:58
**Dataset**: dataset/benchmark_dataset.jsonl
**Records**: 997

## Category Distribution

| Category | Count | Target | Variance |
|----------|-------|--------|---------|
| api_integration | 102 | 100 | +2 |
| tool_misuse | 102 | 100 | +2 |
| context_mismanagement | 102 | 100 | +2 |
| configuration_errors | 102 | 100 | +2 |
| error_handling | 102 | 100 | +2 |
| dependency_issues | 102 | 100 | +2 |
| data_processing | 102 | 100 | +2 |
| security_auth | 95 | 100 | -5 |
| performance_hallucination | 96 | 100 | -4 |
| workflow_orchestration | 92 | 100 | -8 |

## Difficulty Distribution

| Difficulty | Count | % | Target % | Variance |
|-----------|-------|---|---------|---------|
| easy | 298 | 29.8% | 30% | -0.2% |
| medium | 499 | 49.9% | 50% | -0.1% |
| hard | 200 | 20.0% | 20% | +0.0% |

## Quality Checks

- **Duplicate IDs**: PASS
- **Duplicate queries**: PASS
- **Content hash**: PASS
- **Source trace type**: PASS (all dict)
- **Null provenance**: PASS
- **Synthetic records**: PASS
- **Near-dup filter applied**: YES (threshold=0.85)
- **Schema errors**: 0