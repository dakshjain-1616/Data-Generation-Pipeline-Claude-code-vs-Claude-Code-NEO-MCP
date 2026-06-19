# Gap Analysis Report

**Date**: 2026-06-18 12:45:30

_Dataset: benchmark_dataset.jsonl | Records: 874 | Content Hash: `401751e1ccb10f87693e6a1dd221cc2ffd257322b1d3147c5cded8fa7e2f770a`_

## Overview

This report identifies gaps in the benchmark dataset relative to a target of 10 categories × 100 records = 1000 records (ideal balanced total). The dataset contains **874 records** due to a **data-limited stop**: three categories have insufficient real, non-duplicate records to reach 100 and are NOT padded with synthetic data.

## Identified Gaps

### 1. Category Balance Gaps

| Category | Count | Target | Shortfall | Severity | Type |
|----------|-------|--------|----------|----------|------|
| api_integration | 100 | 100 | 0 | — | ✓ exact match |
| tool_misuse | 100 | 100 | 0 | — | ✓ exact match |
| context_mismanagement | 100 | 100 | 0 | — | ✓ exact match |
| configuration_errors | 100 | 100 | 0 | — | ✓ exact match |
| error_handling | 100 | 100 | 0 | — | ✓ exact match |
| dependency_issues | 100 | 100 | 0 | — | ✓ exact match |
| data_processing | 100 | 100 | 0 | — | ✓ exact match |
| security_auth | 72 | 100 | -28 | DOCUMENTED | data-limited stop — real data exhausted |
| performance_hallucination | 72 | 100 | -28 | DOCUMENTED | data-limited stop — real data exhausted |
| workflow_orchestration | 30 | 100 | -70 | DOCUMENTED | data-limited stop — real data exhausted |

#### Data-Limited Stop Documentation

Three categories could not reach 100 records because the merged, deduplicated, near-dedup-filtered real-data pool contained fewer than 100 records. Per the governing decision, NO synthetic records were generated to fill these gaps.

| Category | Available Records | Ceiling Applied |
|----------|-----------------|----------------|
| performance_hallucination | 72 | 72 (data-limited stop) |
| security_auth | 72 | 72 (data-limited stop) |
| workflow_orchestration | 30 | 30 (data-limited stop) |

### 2. Difficulty Balance Gaps

| Difficulty | Count | Actual % | Target % | Tolerance | Variance | Status |
|-----------|-------|---------|---------|-----------|---------|--------|
| easy | 270 | 30.9% | 30% | ±2% | +0.9% | ✓ |
| medium | 430 | 49.2% | 50% | ±2% | -0.8% | ✓ |
| hard | 174 | 19.9% | 20% | ±2% | -0.1% | ✓ |

### 3. Source Diversity Gaps

**Sources found**: 4
  - GitHub Issues: 395 records (45.2%)
  - Stack Overflow: 371 records (42.4%)
  - Reddit QA: 87 records (10.0%)
  - Bug Reports: 21 records (2.4%)

✓ Sufficient source diversity (4 types).

### 4. Tool Diversity Gaps

**Unique tools**: 29
✓ Good tool diversity (29 unique tools).

## Gap Summary

| # | Gap Type | Category | Count | Shortfall | Severity |
|---|----------|----------|-------|----------|----------|
| 1 | category_under | security_auth | 72 | -28 | DOCUMENTED |
| 2 | category_under | performance_hallucination | 72 | -28 | DOCUMENTED |
| 3 | category_under | workflow_orchestration | 30 | -70 | DOCUMENTED |

## Recommendations

For the 3 data-limited categories (security_auth, performance_hallucination, workflow_orchestration), accepting the lower counts as a documented limitation is the appropriate resolution. No synthetic data should be added. Future collection efforts should target these categories to expand the real-data pool.

All difficulty targets are met within ±2% tolerance.