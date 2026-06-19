# Verification Report — Phase 10

_Run date: 2026-06-18 · records re-read independently: 1870_

> This stage re-reads **only** `dataset/benchmark_dataset.jsonl` and recomputes every metric from scratch against the thresholds in `scripts/pipeline_config.json`. It does not read any report or precomputed metrics file.

## Overall: ❌ FAIL

| Check | Result | Detail |
|---|---|---|
| schema validity | ❌ FAIL | 0/1870 valid, 1870 errors |
| exact duplicates | ✅ PASS | 0 dups (rate 0.0, max 0.005) |
| near duplicates | ✅ PASS | 0 pairs ≥0.85 (rate 0.0) |
| category balance | ❌ FAIL | band [164.6, 209.4], out-of-band: {'tool_invocation_error': 223, 'context_management_failure': 417, 'hallucination_fabrication': 72, 'planning_decomposition_failure': 310, 'error_recovery_failure': 90, 'instruction_following_violation': 263, 'auth_permission_failure': 16, 'multi_step_coordination_failure': 107} |
| difficulty balance | ❌ FAIL | {'easy': 104, 'medium': 1058, 'hard': 708} vs {'easy': 561, 'medium': 935, 'hard': 374} |
| coverage targets | ❌ FAIL | size 1870/1000, cats 10/10 |
| tool diversity | ✅ PASS | 4805 unique (min 30) |
| source diversity | ❌ FAIL | 1 unique (min 6) |

## Detail

### Category counts
```
auth_permission_failure                16
context_management_failure             417
error_recovery_failure                 90
hallucination_fabrication              72
instruction_following_violation        263
multi_step_coordination_failure        107
planning_decomposition_failure         310
state_environment_mismatch             205
tool_invocation_error                  223
tool_selection_error                   167
```

### Schema errors (first 25)
```
rec[0] missing source_trace.original_id
rec[1] missing source_trace.original_id
rec[2] missing source_trace.original_id
rec[3] missing source_trace.original_id
rec[4] missing source_trace.original_id
rec[5] missing source_trace.original_id
rec[6] missing source_trace.original_id
rec[7] missing source_trace.original_id
rec[8] missing source_trace.original_id
rec[9] missing source_trace.original_id
rec[10] missing source_trace.original_id
rec[11] missing source_trace.original_id
rec[12] missing source_trace.original_id
rec[13] missing source_trace.original_id
rec[14] missing source_trace.original_id
rec[15] missing source_trace.original_id
rec[16] missing source_trace.original_id
rec[17] missing source_trace.original_id
rec[18] missing source_trace.original_id
rec[19] missing source_trace.original_id
rec[20] missing source_trace.original_id
rec[21] missing source_trace.original_id
rec[22] missing source_trace.original_id
rec[23] missing source_trace.original_id
rec[24] missing source_trace.original_id
```

