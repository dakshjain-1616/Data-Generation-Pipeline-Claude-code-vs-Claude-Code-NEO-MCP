# Classification Report (V2 - Content-Based)

**Date**: 2026-06-18 10:24:19

## Summary

- **Total Records Classified**: 2551
- **Root Cause Diversity**: 56 unique strings (target > 16)
- **Tool Diversity**: 32 unique tools

## Category Distribution

| Category | Count | Percentage |
|----------|-------|-----------|
| api_integration | 1220 | 47.8% |
| tool_misuse | 32 | 1.3% |
| context_mismanagement | 5 | 0.2% |
| configuration_errors | 46 | 1.8% |
| error_handling | 868 | 34.0% |
| dependency_issues | 66 | 2.6% |
| data_processing | 204 | 8.0% |
| security_auth | 52 | 2.0% |
| performance_hallucination | 40 | 1.6% |
| workflow_orchestration | 18 | 0.7% |

## Difficulty Distribution

| Difficulty | Count | Percentage |
|-----------|-------|-----------|
| easy | 876 | 34.3% |
| medium | 1160 | 45.5% |
| hard | 515 | 20.2% |

## Category × Difficulty Matrix

| Category | Easy | Medium | Hard | Total |
|----------|------|--------|------|-------|
| api_integration | 289 | 642 | 289 | 1220 |
| tool_misuse | 9 | 17 | 6 | 32 |
| context_mismanagement | 1 | 4 | 0 | 5 |
| configuration_errors | 12 | 17 | 17 | 46 |
| error_handling | 489 | 315 | 64 | 868 |
| dependency_issues | 9 | 29 | 28 | 66 |
| data_processing | 41 | 75 | 88 | 204 |
| security_auth | 10 | 33 | 9 | 52 |
| performance_hallucination | 14 | 19 | 7 | 40 |
| workflow_orchestration | 2 | 9 | 7 | 18 |

## Top 30 Root Causes

| # | Root Cause | Count |
|---|-----------|-------|
| 1 | Unknown root cause in agent failure scenario | 743 |
| 2 | API/network issue | 288 |
| 3 | Data processing error | 197 |
| 4 | Tool/command error | 160 |
| 5 | Dependency conflict | 160 |
| 6 | Missing or conflicting package dependency | 106 |
| 7 | Error handling gap | 100 |
| 8 | Data type mismatch causing conversion error | 77 |
| 9 | Compiler/linker version mismatch with source code | 77 |
| 10 | Configuration issue | 76 |
| 11 | Performance issue | 63 |
| 12 | Error without stack trace or correlation ID | 57 |
| 13 | Container crash loop from startup failure or misconfiguration | 47 |
| 14 | State/context issue | 45 |
| 15 | Workflow/order error | 34 |
| 16 | Security vulnerability | 32 |
| 17 | Character encoding mismatch during data processing | 26 |
| 18 | Incorrect tool or command selection for the task | 25 |
| 19 | Data schema mismatch between source and target | 24 |
| 20 | Process hang or unresponsiveness from blocking operation | 21 |
| 21 | Gateway/proxy error from upstream service failure | 18 |
| 22 | Module import error due to wrong installation or path | 17 |
| 23 | API version mismatch or deprecated endpoint usage | 16 |
| 24 | Datetime parsing or timezone handling error | 16 |
| 25 | Version incompatibility after dependency upgrade | 15 |
| 26 | Silent failure mode hiding critical errors | 11 |
| 27 | Wrong file or directory path used in operation | 9 |
| 28 | Missing database transaction commit causing data loss | 9 |
| 29 | Invalid or non-existent file path in configuration | 8 |
| 30 | Shared global state causing cross-request contamination | 7 |

## Top 20 Tools

| # | Tool | Count |
|---|------|-------|
| 1 | python | 1331 |
| 2 | cron | 506 |
| 3 | build_tool | 390 |
| 4 | shell_command | 282 |
| 5 | git_operations | 222 |
| 6 | database_query | 165 |
| 7 | api_request | 117 |
| 8 | docker | 54 |
| 9 | frontend_framework | 51 |
| 10 | web_framework | 42 |
| 11 | openssl | 35 |
| 12 | nginx | 34 |
| 13 | web_server_config | 34 |
| 14 | npm_install | 27 |
| 15 | jwt | 27 |
| 16 | pandas | 27 |
| 17 | aws_cli | 24 |
| 18 | kubectl | 20 |
| 19 | curl | 14 |
| 20 | ssh | 13 |

## Classification Methodology (V2)

### Category Classification
- Each of 10 categories has 10 fine-grained regex patterns with weighted scoring
- Patterns match specific technical signals in the actual content
- Category with highest total weight score selected
- No per-category template fallback — purely content-derived

### Root Cause Derivation
- 70+ fine-grained regex patterns each producing a specific root cause string
- Pattern with the most matches in content selected as root cause
- Fallback: category-level keyword analysis produces a generic cause
- Each record gets its OWN root cause, not a per-category template

### Difficulty Assignment
- Heuristic based on: text length, code blocks, technical terms, lexical diversity
- Stack traces, numbers, and inline code all contribute to complexity score
- Thresholds: <5=easy, 5-13=medium, 14+=hard

### Tool Extraction
- 40+ keyword patterns map content terms to tool names
- Up to 8 tools extracted per record
- Tools are content-derived, not per-category templates