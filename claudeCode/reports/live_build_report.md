# Live Real-Data Build Report

_Run date: 2026-06-18 · primary artifact: `dataset/benchmark_dataset.jsonl`
(sha256 `369dddc5f0f94999cfa892c41516f2eb74cbecf6a424b9c684dd513af2eded3d`)_

This documents the **real-data** build, in which records are derived from actual
scraped GitHub/Stack Overflow issues and structured by an LLM — as opposed to the
deterministic synthetic build (preserved at `benchmark_dataset.synthetic.jsonl`).

## Credentials used
- **GitHub PAT** (authenticated scrape, 5,000 req/hr) — the only required credential.
- **OpenRouter API key** → model **`deepseek/deepseek-v4-flash`** for extraction.
- (Stack Overflow / Reddit: anonymous, best-effort.)

> ⚠️ Both credentials were entered into the build session and must be **rotated/revoked**.

## Stage 1 — Collection (`collect_data.py --live-full`)
- GitHub-primary scrape across 10 category query-sets, authenticated, throttled to
  ~30 req/min.
- **3,565 real items** fetched (3,495 GitHub issues + 70 Stack Overflow), 0 errors.
- Frozen to `data/raw/live_snapshot.json` (the reproducibility anchor for real mode).

## Stage 2 — Extraction (`extract.py`, OpenRouter / DeepSeek)
- Provider: **OpenRouter**, model **deepseek/deepseek-v4-flash**, 24 concurrent
  workers, temperature 0, JSON-mode, 2 retries / 25s timeout, per-item heuristic
  fallback on failure.
- Processed **2,000** snapshot items → **1,876 records** (124 dropped below the
  0.55 confidence gate; 79 items, ~4%, fell back to the heuristic on LLM errors).
- Each record: LLM-rephrased `user_query`, extracted `root_cause`, classified
  `category`/`difficulty`, `expected_tools`; **real GitHub permalink** retained in
  `source_trace.url_pattern` / `source_ref`.
- **Cost: ~$1.80 total** for the session (DeepSeek-flash is ~$0.0002/call).

## Stage 3 — Funnel (clean → dedup → classify)
- 1,876 → clean **1,870** → dedup **1,870** (0 exact, few near) → classified pool
  **1,870** real records.
- Independent keyword-classifier ↔ DeepSeek-label agreement: **61.3%** (real text is
  noisier than synthetic; this is a validation signal, not a gate).

## Stage 4 — Construction + Remediation (real-first)
- Merged pool = 1,870 real + 1,361 synthetic; construction selects **real-first**
  per difficulty bucket; remediation rebalances categories to exactly 100 each
  using difficulty-matched swaps (preserving 300/500/200).
- Remediation swaps: **218**.

## Result
| Metric | Value |
|---|---|
| Final records | **1,000** |
| **Real (DeepSeek-extracted) share** | **606 (61%)** — 605 LLM + 1 heuristic |
| Synthetic top-up | 394 (39%) |
| Distinct real GitHub repos represented | **424** |
| Difficulty | 300 / 500 / 200 (exact) |
| Category balance | 100 / 100 (all) |
| Independent verification | **PASS (8/8)** — see `verification_report.md` |

### Real share by category (real / synthetic)
| Category | Real | Synthetic |
|---|---|---|
| context_management_failure | 90 | 10 |
| instruction_following_violation | 93 | 7 |
| state_environment_mismatch | 85 | 15 |
| tool_selection_error | 79 | 21 |
| planning_decomposition_failure | 73 | 27 |
| tool_invocation_error | 68 | 32 |
| hallucination_fabrication | 38 | 62 |
| multi_step_coordination_failure | 38 | 62 |
| error_recovery_failure | 36 | 64 |
| auth_permission_failure | 6 | 94 |

Synthetic top-up concentrates where real GitHub yielded few clean, confidently
classified incidents for that class (notably `auth_permission_failure`). Scaling
real share there needs more targeted queries + comment-body fetching.

## Reproducibility (real mode)
Unlike the synthetic build (seed → byte-identical), the real build is reproducible
against the **frozen snapshot** `data/raw/live_snapshot.json` (hash it) plus the
extraction `model`/`temperature`. Re-running `extract.py` on the same snapshot with
the same model is near-deterministic (temp 0); LLM nondeterminism is the only drift.

## Honest quality caveats
1. **`expected_tools` vocabulary is uncontrolled** in real records — DeepSeek emits
   free-form tool names per issue (high unique count). Realistic, but for a
   controlled benchmark these should be normalized to a canonical tool ontology.
2. **Classifier agreement 61%** on real data — the independent keyword classifier
   and DeepSeek disagree on ~39% of categories; real incidents are often
   multi-label. A human adjudication pass is recommended before external release.
3. **Category skew** — real GitHub over-represents context/instruction/tooling
   issues and under-represents auth; the synthetic top-up corrects balance but
   dilutes "realness" in those classes.
4. ~4% of records used the **heuristic fallback** (LLM error/timeout).

## Reproduce
```bash
export GITHUB_TOKEN=...; export OPENROUTER_API_KEY=...
cd scripts
python3 collect_data.py --live-full      # -> data/raw/live_snapshot.json
python3 extract.py --limit 2000          # DeepSeek extraction -> raw_records.jsonl
./build_real.sh                          # funnel + real-first construct + verify
```
