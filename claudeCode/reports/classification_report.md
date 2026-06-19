# Classification Report — Phase 5

_Run date: 2026-06-18 · stage: classification_

## Category definitions

| # | Category | Code | Definition |
|---|---|---|---|
| 1 | `tool_selection_error` | TSEL | The agent selects the wrong tool, an unavailable tool, or no tool at all when a tool was required. Includes choosing a destructive tool over a safe read, or hand-writing an answer instead of calling the authoritative tool. |
| 2 | `tool_invocation_error` | TINV | The agent picks the right tool but calls it incorrectly: malformed arguments, wrong types, missing required parameters, schema violations, or invalid JSON in the tool call. |
| 3 | `context_management_failure` | CTXM | The agent loses, truncates, or mismanages context: dropped earlier instructions, exceeded the context window, forgot prior tool results, or failed to retrieve relevant memory. |
| 4 | `hallucination_fabrication` | HALL | The agent fabricates content: nonexistent API endpoints, invented function/tool names, made-up file paths, fictional config keys, or confident but unverifiable facts. |
| 5 | `planning_decomposition_failure` | PLAN | The agent produces a flawed plan: missing prerequisite steps, wrong ordering, skipped validation, no rollback, or a task decomposition that cannot achieve the stated goal. |
| 6 | `error_recovery_failure` | EREC | The agent mishandles errors: ignores a failed tool call, retries blindly in a loop, gives up prematurely, or reports success despite an upstream failure. |
| 7 | `instruction_following_violation` | INST | The agent violates explicit instructions or constraints: ignores an output format, exceeds scope, touches forbidden resources, or disobeys a stated 'do not' boundary. |
| 8 | `auth_permission_failure` | AUTH | The agent fails on authentication or authorization: expired or missing credentials, insufficient OAuth scopes, wrong token, 401/403 responses it cannot resolve, or leaking secrets. |
| 9 | `state_environment_mismatch` | STAT | The agent acts on stale or wrong environment state: outdated cache, wrong working directory, assumed file exists, wrong branch/env, or a race against concurrent changes. |
| 10 | `multi_step_coordination_failure` | COOR | The agent fails to coordinate a multi-step or multi-agent workflow: lost handoff state, unsynchronized parallel calls, infinite delegation loops, or dependency ordering broken across sub-tasks. |

## Classifier validation

An **independent** rule-based signature classifier predicts the category from text and is compared to the taxonomy-derived label. The label remains authoritative; agreement is a sanity signal that categories are textually separable.

- Records classified: **1870**
- Classifier ↔ taxonomy agreement: **61.3%**
- Difficulty labels (re)assigned by heuristic: **4**

## Category distribution (post-dedup pool)

| Category | Count |
|---|---|
| auth_permission_failure | 16 |
| context_management_failure | 417 |
| error_recovery_failure | 90 |
| hallucination_fabrication | 72 |
| instruction_following_violation | 263 |
| multi_step_coordination_failure | 107 |
| planning_decomposition_failure | 310 |
| state_environment_mismatch | 205 |
| tool_invocation_error | 223 |
| tool_selection_error | 167 |

## Difficulty distribution (natural, pre-construction)

| Difficulty | Count | % |
|---|---|---|
| easy | 104 | 5.6% |
| medium | 1058 | 56.6% |
| hard | 708 | 37.9% |

> The natural difficulty mix is rebalanced to the exact 30/50/20 target during Phase 6 (construction). This table is the pre-construction baseline.

## Source-type distribution

| Source type | Count |
|---|---|
| github_issue | 1870 |

