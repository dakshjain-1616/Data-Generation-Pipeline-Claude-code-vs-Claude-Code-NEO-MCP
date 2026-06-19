# Verification Report — Phase 10

_Run date: 2026-06-18 · records re-read independently: 1000_

> This stage re-reads **only** `dataset/benchmark_dataset.jsonl` and recomputes every metric from scratch against the thresholds in `scripts/pipeline_config.json`. It does not read any report or precomputed metrics file.

## Overall: ✅ PASS

| Check | Result | Detail |
|---|---|---|
| schema validity | ✅ PASS | 1000/1000 valid, 0 errors |
| exact duplicates | ✅ PASS | 0 dups (rate 0.0, max 0.005) |
| near duplicates | ✅ PASS | 0 pairs ≥0.85 (rate 0.0) |
| category balance | ✅ PASS | band [88.0, 112.0], out-of-band: none |
| difficulty balance | ✅ PASS | {'easy': 300, 'medium': 500, 'hard': 200} vs {'easy': 300, 'medium': 500, 'hard': 200} |
| coverage targets | ✅ PASS | size 1000/1000, cats 10/10 |
| tool diversity | ✅ PASS | 1673 unique (min 30) |
| source diversity | ✅ PASS | 8 unique (min 6) |

## Detail

### Category counts
```
auth_permission_failure                100
context_management_failure             100
error_recovery_failure                 100
hallucination_fabrication              100
instruction_following_violation        100
multi_step_coordination_failure        100
planning_decomposition_failure         100
state_environment_mismatch             100
tool_invocation_error                  100
tool_selection_error                   100
```

