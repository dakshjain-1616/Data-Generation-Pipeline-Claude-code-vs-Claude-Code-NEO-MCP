# Coverage Report — Phase 7  (v1)

_Run date: 2026-06-18 · dataset: `v1` · records: 1000_

> This coverage analysis runs on the **constructed candidate** and feeds Phase 8 gap detection and Phase 9 remediation. Authoritative post-remediation coverage + PASS/FAIL is in `verification_report.md`.

## Category coverage

- mean=100.0 · std=51.35 · variance=2636.4 · coeff-of-variation=0.5135 · min=17 · max=183

| Category | Count |
|---|---|
| tool_selection_error | 101 |
| tool_invocation_error | 138 |
| context_management_failure | 183 |
| hallucination_fabrication | 64 |
| planning_decomposition_failure | 136 |
| error_recovery_failure | 67 |
| instruction_following_violation | 160 |
| auth_permission_failure | 17 |
| state_environment_mismatch | 96 |
| multi_step_coordination_failure | 38 |

## Difficulty coverage

- **Exact compliance with 30/50/20:** YES

| Difficulty | Actual | Target |
|---|---|---|
| easy | 300 | 300 |
| medium | 500 | 500 |
| hard | 200 | 200 |

## Tool coverage

- unique tools: **2181** · tool entropy: 10.216 bits

| Tool | Frequency |
|---|---|
| read_file | 68 |
| call_rest_api | 54 |
| validate_schema | 54 |
| write_file | 44 |
| fetch_url | 41 |
| sql_query | 36 |
| retry | 31 |
| decompose_task | 30 |
| retrieve_context | 29 |
| delete_file | 27 |
| http_request | 27 |
| web_search | 25 |
| list_directory | 22 |
| vector_search | 22 |
| run_tests | 21 |

_(top 15 of 2181 tools)_

## Source coverage

- unique source types: **6** · entropy: 0.809 bits

| Source type | Count |
|---|---|
| github_issue | 850 |
| stackoverflow_question | 111 |
| reddit_thread | 14 |
| github_discussion | 10 |
| support_ticket_public | 9 |
| docs_issue_tracker | 6 |

## Failure coverage

- unique root causes: **900** (diversity ratio 0.9)
- unique scenarios (category×tech×resource): **901**
- unique technologies represented: **331**

