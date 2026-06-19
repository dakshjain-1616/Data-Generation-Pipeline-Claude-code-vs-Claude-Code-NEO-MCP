# Adversarial Verification Report

**Date**: 2026-06-18 13:26:27
**Dataset**: dataset/benchmark_dataset.jsonl
**Result**: ALL PASS
**Warnings**: 3

## Summary

**Overall**: ✅ PASS
**Checks Passed**: 10/10
**Checks Failed**: 0/10
**Warnings**: 3

## Per-Check Results

| # | Check | Status | Details |
|---|------|--------|---------|
| 1 | (a) Duplicate IDs — FAIL if any | ✅ PASS | All 874 IDs are unique |
| 2 | (b) Duplicate user_query (exact match) — FAIL if any | ✅ PASS | All 874 queries are unique |
| 3 | (c) Near-duplicate detection (cosine >= 0.85) — FAIL if any remain | ✅ PASS | No near-duplicate pairs found (threshold=0.85) |
| 4 | (d) source_trace type consistency — ALL must be dict | ✅ PASS | All 874 records have dict-type source_trace |
| 5 | (e) Null provenance — FAIL if any null source_trace fields | ✅ PASS | All 874 records have complete provenance |
| 6 | (f) Field TYPE validation — expected_tools must be list, etc. | ✅ PASS | All 874 records pass field type validation (10 fields checked) |
| 7 | (g) Difficulty within ±2% of 30/50/20 target (based on achieved total) — FAIL if off | ✅ PASS |    easy: 270 (30.9%) — target 30% ±2% ✅ |
| 8 | (h) Category balance 100±2 per category — BELOW 100 is WARN (data-limited), ABOVE 102 is FAIL | ✅ PASS |    api_integration: 100 ✅ |
| 9 | (i) Synthetic records — FAIL if any | ✅ PASS | All 874 records are organic (no synthetic records) |
| 10 | (j) Content hash consistency — FAIL if any missing | ✅ PASS |    All 874 records have valid content_hash |

## Category Distribution

| Category | Count | Expected | Status |
|----------|-------|----------|--------|
| api_integration | 100 | 100±2 | ✅ |
| configuration_errors | 100 | 100±2 | ✅ |
| context_mismanagement | 100 | 100±2 | ✅ |
| data_processing | 100 | 100±2 | ✅ |
| dependency_issues | 100 | 100±2 | ✅ |
| error_handling | 100 | 100±2 | ✅ |
| performance_hallucination | 72 | 100±2 | ⚠️ WARN (data-limited) |
| security_auth | 72 | 100±2 | ⚠️ WARN (data-limited) |
| tool_misuse | 100 | 100±2 | ✅ |
| workflow_orchestration | 30 | 100±2 | ⚠️ WARN (data-limited) |

## Difficulty Distribution

| Difficulty | Count | % | Target ±2% | Status |
|-----------|-------|---|-----------|--------|
| easy | 270 | 30.9% | 30±2% | ✅ |
| medium | 430 | 49.2% | 50±2% | ✅ |
| hard | 174 | 19.9% | 20±2% | ✅ |

## Warnings

-    security_auth: 72 (target 100±2, LOW) — WARN (documented data-limited stop, ceiling ~72)
-    performance_hallucination: 72 (target 100±2, LOW) — WARN (documented data-limited stop, ceiling ~72)
-    workflow_orchestration: 30 (target 100±2, LOW) — WARN (documented data-limited stop, ceiling ~30)

## Provenance

- **Total records**: 874
- **Synthetic records**: 0
- **Missing content_hash**: 0
- **Invalid content_hash**: 0
- **Null provenance**: 0