# Coverage Analysis Report

**Date**: 2026-06-18 12:45:30

_Dataset: benchmark_dataset.jsonl | Records: 874 | Content Hash: `401751e1ccb10f87693e6a1dd221cc2ffd257322b1d3147c5cded8fa7e2f770a`_

## 1. Category Distribution

| Category | Count | % of Total | Ideal % | Variance | Status |
|----------|-------|-----------|---------|---------|--------|
| api_integration | 100 | 11.4% | 10.0% | +1.4% | ✓ |
| tool_misuse | 100 | 11.4% | 10.0% | +1.4% | ✓ |
| context_mismanagement | 100 | 11.4% | 10.0% | +1.4% | ✓ |
| configuration_errors | 100 | 11.4% | 10.0% | +1.4% | ✓ |
| error_handling | 100 | 11.4% | 10.0% | +1.4% | ✓ |
| dependency_issues | 100 | 11.4% | 10.0% | +1.4% | ✓ |
| data_processing | 100 | 11.4% | 10.0% | +1.4% | ✓ |
| security_auth | 72 | 8.2% | 10.0% | -1.8% | ✓ |
| performance_hallucination | 72 | 8.2% | 10.0% | -1.8% | ✓ |
| workflow_orchestration | 30 | 3.4% | 10.0% | -6.6% | ⚠️ (data-limited stop) |

## 2. Difficulty Distribution

| Difficulty | Count | % of Total | Target % | Variance | Status |
|-----------|-------|-----------|---------|---------|--------|
| easy | 270 | 30.9% | 30% | +0.9% | ✓ |
| medium | 430 | 49.2% | 50% | -0.8% | ✓ |
| hard | 174 | 19.9% | 20% | -0.1% | ✓ |

## 3. Category × Difficulty Matrix

| Category | Easy | Medium | Hard | Total |
|----------|------|--------|------|-------|
| api_integration | 2 | 54 | 44 | 100 |
| tool_misuse | 39 | 52 | 9 | 100 |
| context_mismanagement | 40 | 54 | 6 | 100 |
| configuration_errors | 33 | 44 | 23 | 100 |
| error_handling | 52 | 31 | 17 | 100 |
| dependency_issues | 24 | 57 | 19 | 100 |
| data_processing | 29 | 44 | 27 | 100 |
| security_auth | 17 | 43 | 12 | 72 |
| performance_hallucination | 28 | 35 | 9 | 72 |
| workflow_orchestration | 6 | 16 | 8 | 30 |

## 4. Source Diversity

**Distinct source types**: 4

| Source | Count | Percentage |
|--------|-------|-----------|
| Bug Reports | 21 | 2.4% |
| GitHub Issues | 395 | 45.2% |
| Reddit QA | 87 | 10.0% |
| Stack Overflow | 371 | 42.4% |

## 5. Tool Diversity

**Unique tools**: 29

| Tool | Frequency | Frequency % |
|------|----------|------------|
| python | 678 | 77.6% |
| cron | 86 | 9.8% |
| build_tool | 71 | 8.1% |
| shell_command | 53 | 6.1% |
| git_operations | 36 | 4.1% |
| database_query | 28 | 3.2% |
| openssl | 14 | 1.6% |
| docker | 12 | 1.4% |
| frontend_framework | 11 | 1.3% |
| api_request | 11 | 1.3% |
| nginx | 10 | 1.1% |
| web_server_config | 10 | 1.1% |
| web_framework | 9 | 1.0% |
| ssh | 7 | 0.8% |
| npm_install | 6 | 0.7% |
| pandas | 5 | 0.6% |
| aws_cli | 4 | 0.5% |
| jwt | 4 | 0.5% |
| curl | 2 | 0.2% |
| ansible | 2 | 0.2% |
| pip_install | 2 | 0.2% |
| terraform | 2 | 0.2% |
| ci_cd | 1 | 0.1% |
| ml_framework | 1 | 0.1% |
| docker_compose | 1 | 0.1% |

## 6. Root Cause Diversity

**Unique root causes**: 43

| Root Cause | Frequency | % of Total |
|-----------|----------|-----------|
|  | 506 | 57.9% |
| Unknown root cause in agent failure scenario | 61 | 7.0% |
| Dependency conflict | 29 | 3.3% |
| Missing or conflicting package dependency | 29 | 3.3% |
| API/network issue | 23 | 2.6% |
| Data processing error | 23 | 2.6% |
| Data type mismatch causing conversion error | 21 | 2.4% |
| Performance issue | 19 | 2.2% |
| Tool/command error | 17 | 1.9% |
| Error without stack trace or correlation ID | 17 | 1.9% |
| Security vulnerability | 15 | 1.7% |
| Error handling gap | 14 | 1.6% |
| Compiler/linker version mismatch with source code | 12 | 1.4% |
| Container crash loop from startup failure or misconfiguration | 8 | 0.9% |
| Workflow/order error | 7 | 0.8% |

## 7. Synthetic Content Check

**Synthetic records**: 0

All records are organic (no synthetic augmentation). Three categories are data-limited due to genuine real-data exhaustion: performance_hallucination (72 real records available after dedup), security_auth (72 real records available after dedup), workflow_orchestration (30 real records available after dedup).