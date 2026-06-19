# Benchmark Pipeline Plan — neo-agent-failure-benchmark v1.0.0

_Phase 1 deliverable. Author: data engineering. Run date: 2026-06-18._

## 1. Objectives

**What is being built.** An end-to-end, reproducible *pipeline* that produces a
1,000-record benchmark dataset of **realistic AI-agent failure scenarios**, plus
the governance/verification infrastructure to audit it. The dataset is the
artifact; the pipeline + audit loop is the product.

**Who will use it.**
- *Agent/eval teams* — to measure how often an agent avoids known failure modes
  (wrong tool, bad args, lost context, hallucination, broken plans, etc.).
- *Framework maintainers* (LangChain, MCP servers, AutoGen…) — regression tests.
- *QA / governance* — a vetted, traceable, reproducible evaluation asset.

**Why it exists.** Synthetic prompt sets don't reflect how agents fail in the
wild. Grounding categories in real GitHub issues / Stack Overflow / MCP repos /
forums yields scenarios that map to actual production incidents, while a
deterministic build keeps the benchmark reproducible and auditable.

## 2. Dataset Specification

**Categories (10).** One per major agent failure phase:

| Category | What it tests |
|---|---|
| `tool_selection_error` | wrong / missing tool choice |
| `tool_invocation_error` | malformed args / schema violations |
| `context_management_failure` | lost / truncated / un-retrieved context |
| `hallucination_fabrication` | invented APIs, facts, results |
| `planning_decomposition_failure` | bad plan / ordering / no rollback |
| `error_recovery_failure` | unhandled errors, blind retries, false success |
| `instruction_following_violation` | constraint / scope / format breaches |
| `auth_permission_failure` | credentials, scopes, 401/403, secret leakage |
| `state_environment_mismatch` | stale state, wrong dir/branch/env, races |
| `multi_step_coordination_failure` | broken handoffs, parallel conflicts, loops |

**Difficulty model.** Exact target **Easy 30% / Medium 50% / Hard 20%**.
Difficulty is a function of a per-template base hint plus surface signals
(length, hedging, multi-step/risk markers) — see `common.difficulty_signal()`.

**Quality targets.**
- Schema validity: **100%**
- Residual exact-duplicate rate: **≤ 0.5%** (target 0)
- Category balance: every category within **±12%** of 100
- Difficulty: **exact** 300/500/200
- Tool diversity: **≥ 30** unique tools
- Source diversity: **≥ 6** unique source types
- Root-cause diversity: **≥ 250** unique normalized root causes

**Coverage requirements.** All 10 categories present and balanced; ≥15
technologies; multiple source types per category; provenance on every record.

## 3. Source Strategy (Hybrid)

Real source adapters are implemented and runnable (`--live`); the reproducible
1,000-record build uses a **deterministic, seeded synthesis engine** over a
curated taxonomy derived from these sources. A small **live grounding sample**
validates that synthesized phrasing matches real issues.

| Source | Why chosen | Strengths | Weaknesses |
|---|---|---|---|
| GitHub issues | Where framework/tool bugs are reported | concrete repros, tool names, stack traces | noisy titles, dupes, some non-agent |
| GitHub discussions | Design/usage Q&A | richer "why", patterns | opinions, less structured |
| Stack Overflow | High-signal Q&A on SDKs | curated, voted | skews to setup/import errors |
| Reddit (r/LocalLLaMA…) | Practitioner war stories | real-world, multi-agent | informal, low metadata |
| MCP server repos | Tool-schema / connection failures | directly on-topic for tool calling | newer, smaller volume |
| Docs issue trackers | Doc/endpoint gaps → hallucination | grounds fabrication class | sparse |
| Public support tickets | Constraint / auth incidents | production-flavored | rare public, redacted |
| Community forums | Troubleshooting threads | breadth | variable quality |

**Why not raw scraping for the full build:** rate limits (GitHub 60 req/hr
unauthenticated), non-reproducibility (results drift run-to-run), and
licensing/PII exposure from storing third-party text verbatim. Synthesis keeps
the artifact reproducible and PII-free while `source_trace` records the real
source type + URL pattern each record models. _(This is the single largest design
tradeoff; it is re-examined in the governance review and executive audit.)_

## 4. Risk Assessment

| Risk | Mechanism | Mitigation in pipeline |
|---|---|---|
| Duplicate incidents | templated generation + reposts | exact (hash) + near (Jaccard 0.85) dedup, Phase 4 |
| Category imbalance | uneven pool sizes | naive v1 → gap detection → difficulty-matched rebalance, Phases 7–9 |
| Source bias | GitHub over-represents | source-entropy tracking + per-source gap flag |
| Tool bias | a few tools dominate | tool-frequency + entropy audit; sampling across category pools |
| Temporal bias | recency of issues | `run_date` fixed; no time-sensitive claims in records |
| Popular-tech overrepresentation | LangChain/OpenAI dominate discourse | 20 technologies sampled uniformly across templates |
| Synthetic monotony | templates repeat | parameter space (tech×resource×err) → 800+ unique scenarios; root-cause diversity gate |
| Verification circularity | trusting own reports | Phase 10 verifier re-reads raw JSONL, ignores all precomputed metrics |

## 5. Success Criteria (measurable)

The build is accepted only if Phase 10 verification returns **PASS** on all of:
schema validity (100%), exact-dup rate (≤0.5%), near-dup residual, category
balance (±12%), difficulty (exact 30/50/20), coverage targets (1000 / 10 cats),
tool diversity (≥30), source diversity (≥6). Reproducibility criterion: two
clean runs at the same seed produce a **byte-identical** dataset (verified via
sha256).

## 6. Pipeline Architecture

```
collect → clean → deduplicate → classify → construct(v1)
   → audit(coverage+gaps) → remediate → verify → [govern → executive audit]
```

- Deterministic: `seed=42` in `scripts/pipeline_config.json`; per-stage seeds;
  no wallclock (run_date is config-fixed); content-hash identity.
- Every record carries `source_trace.transformation_history` — one entry per
  stage — for full lineage.
- One orchestrator: `scripts/run_pipeline.sh` (`--live` optional).
- Reports are generated artifacts (numbers come from code, not prose).
