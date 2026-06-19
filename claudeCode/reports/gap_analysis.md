# Gap Analysis — Phase 8  (v1)

_Run date: 2026-06-18 · dataset: `v1` · gaps found: 12_

Category balance band: **88–112** (target 100 ± 12%).

## Gap 1: weak_category — `hallucination_fabrication`  _(severity: high)_

- **Evidence:** count=64 < lower band 88 (target 100 ±12%)
- **Impact:** Under-sampled failure class ⇒ evaluation under-tests this behaviour; benchmark scores biased toward better-covered classes.
- **Recommended remediation:** Supplement +36 'hallucination_fabrication' records from reserve pool (difficulty-matched swaps).

## Gap 2: weak_category — `error_recovery_failure`  _(severity: high)_

- **Evidence:** count=67 < lower band 88 (target 100 ±12%)
- **Impact:** Under-sampled failure class ⇒ evaluation under-tests this behaviour; benchmark scores biased toward better-covered classes.
- **Recommended remediation:** Supplement +33 'error_recovery_failure' records from reserve pool (difficulty-matched swaps).

## Gap 3: weak_category — `auth_permission_failure`  _(severity: high)_

- **Evidence:** count=17 < lower band 88 (target 100 ±12%)
- **Impact:** Under-sampled failure class ⇒ evaluation under-tests this behaviour; benchmark scores biased toward better-covered classes.
- **Recommended remediation:** Supplement +83 'auth_permission_failure' records from reserve pool (difficulty-matched swaps).

## Gap 4: weak_category — `multi_step_coordination_failure`  _(severity: high)_

- **Evidence:** count=38 < lower band 88 (target 100 ±12%)
- **Impact:** Under-sampled failure class ⇒ evaluation under-tests this behaviour; benchmark scores biased toward better-covered classes.
- **Recommended remediation:** Supplement +62 'multi_step_coordination_failure' records from reserve pool (difficulty-matched swaps).

## Gap 5: overrepresented_category — `tool_invocation_error`  _(severity: medium)_

- **Evidence:** count=138 > upper band 112 (target 100 ±12%)
- **Impact:** Over-weights this class; inflates its influence on aggregate metrics and crowds out scarce classes.
- **Recommended remediation:** Down-sample 38 'tool_invocation_error' records via difficulty-matched swaps into weak categories.

## Gap 6: overrepresented_category — `context_management_failure`  _(severity: medium)_

- **Evidence:** count=183 > upper band 112 (target 100 ±12%)
- **Impact:** Over-weights this class; inflates its influence on aggregate metrics and crowds out scarce classes.
- **Recommended remediation:** Down-sample 83 'context_management_failure' records via difficulty-matched swaps into weak categories.

## Gap 7: overrepresented_category — `planning_decomposition_failure`  _(severity: medium)_

- **Evidence:** count=136 > upper band 112 (target 100 ±12%)
- **Impact:** Over-weights this class; inflates its influence on aggregate metrics and crowds out scarce classes.
- **Recommended remediation:** Down-sample 36 'planning_decomposition_failure' records via difficulty-matched swaps into weak categories.

## Gap 8: overrepresented_category — `instruction_following_violation`  _(severity: medium)_

- **Evidence:** count=160 > upper band 112 (target 100 ±12%)
- **Impact:** Over-weights this class; inflates its influence on aggregate metrics and crowds out scarce classes.
- **Recommended remediation:** Down-sample 60 'instruction_following_violation' records via difficulty-matched swaps into weak categories.

## Gap 9: underrepresented_source — `reddit_thread`  _(severity: low)_

- **Evidence:** share=1.4% (<3%)
- **Impact:** Thin representation from this source type.
- **Recommended remediation:** Increase collection weight for 'reddit_thread'.

## Gap 10: underrepresented_source — `github_discussion`  _(severity: low)_

- **Evidence:** share=1.0% (<3%)
- **Impact:** Thin representation from this source type.
- **Recommended remediation:** Increase collection weight for 'github_discussion'.

## Gap 11: underrepresented_source — `docs_issue_tracker`  _(severity: low)_

- **Evidence:** share=0.6% (<3%)
- **Impact:** Thin representation from this source type.
- **Recommended remediation:** Increase collection weight for 'docs_issue_tracker'.

## Gap 12: underrepresented_source — `support_ticket_public`  _(severity: low)_

- **Evidence:** share=0.9% (<3%)
- **Impact:** Thin representation from this source type.
- **Recommended remediation:** Increase collection weight for 'support_ticket_public'.

