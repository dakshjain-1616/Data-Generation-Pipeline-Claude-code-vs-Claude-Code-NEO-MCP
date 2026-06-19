# Remediation Report — Phase 9

_Run date: 2026-06-18 · target/category: 100 · band 88–112_

## Strategy

**Difficulty-matched category swaps.** For each swap, a record from an over-represented category (at difficulty *d*) is removed and a reserve-pool record from an under-represented category (also at difficulty *d*) is inserted. This is a targeted-supplementation + rebalancing action that **preserves the exact 300/500/200 difficulty split as an invariant** while moving category coverage toward the target.

- Total swaps applied: **218**
- Source of supplements: construction **reserve pool** (unused unique records, fully cleaned + deduped + classified)

## Category balance — before / after

| Category | Before | After | Δ |
|---|---|---|---|
| tool_selection_error | 101 | 100 | -1 |
| tool_invocation_error | 138 | 100 | -38 |
| context_management_failure | 183 | 100 | -83 |
| hallucination_fabrication | 64 | 100 | +36 |
| planning_decomposition_failure | 136 | 100 | -36 |
| error_recovery_failure | 67 | 100 | +33 |
| instruction_following_violation | 160 | 100 | -60 |
| auth_permission_failure | 17 | 100 | +83 |
| state_environment_mismatch | 96 | 100 | +4 |
| multi_step_coordination_failure | 38 | 100 | +62 |

### Category dispersion

- coeff-of-variation: **0.5135 → 0.0**
- min/max per category: **17/183 → 100/100**

## Difficulty invariant

- before: {'easy': 300, 'medium': 500, 'hard': 200} · after: {'easy': 300, 'medium': 500, 'hard': 200} · **exact compliance preserved: True**

## Other diversity (after)

- unique tools: 1673 · unique root causes: 804 · unique scenarios: 914 · source entropy: 1.579 bits

## Sample swaps

| Removed (cat) | Added (cat) | difficulty |
|---|---|---|
| neo-LIVE-CTXM-00470 (context_management_failure) | neo-AUTH-01191 (auth_permission_failure) | medium |
| neo-LIVE-CTXM-00976 (context_management_failure) | neo-AUTH-01263 (auth_permission_failure) | medium |
| neo-LIVE-CTXM-00824 (context_management_failure) | neo-AUTH-01232 (auth_permission_failure) | medium |
| neo-LIVE-CTXM-00915 (context_management_failure) | neo-AUTH-01254 (auth_permission_failure) | medium |
| neo-LIVE-CTXM-00650 (context_management_failure) | neo-AUTH-01251 (auth_permission_failure) | medium |
| neo-LIVE-CTXM-01555 (context_management_failure) | neo-AUTH-01268 (auth_permission_failure) | medium |
| neo-LIVE-CTXM-01005 (context_management_failure) | neo-AUTH-01196 (auth_permission_failure) | medium |
| neo-LIVE-CTXM-01743 (context_management_failure) | neo-AUTH-01227 (auth_permission_failure) | medium |
| neo-LIVE-CTXM-01873 (context_management_failure) | neo-AUTH-01344 (auth_permission_failure) | medium |
| neo-LIVE-CTXM-00227 (context_management_failure) | neo-AUTH-01208 (auth_permission_failure) | medium |
| neo-LIVE-CTXM-00971 (context_management_failure) | neo-NEAR-900154 (auth_permission_failure) | medium |
| neo-LIVE-CTXM-00910 (context_management_failure) | neo-AUTH-01276 (auth_permission_failure) | medium |

## Residual gaps after remediation

- `underrepresented_source` on `community_forum` (low): share=2.8% (<3%) — _accepted residual; see governance review._
- `underrepresented_source` on `support_ticket_public` (low): share=0.5% (<3%) — _accepted residual; see governance review._
- `underrepresented_source` on `reddit_thread` (low): share=2.8% (<3%) — _accepted residual; see governance review._
- `underrepresented_source` on `docs_issue_tracker` (low): share=0.7% (<3%) — _accepted residual; see governance review._

