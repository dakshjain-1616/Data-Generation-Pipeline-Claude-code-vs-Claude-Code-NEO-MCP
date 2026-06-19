# Deduplication Report — Phase 4

_Run date: 2026-06-18 · stage: dedup_

## Methodology

**Pass 1 — Exact duplicates:** SHA1 over `normalize(user_query + root_cause)`. First occurrence is the representative; subsequent identical records are dropped.

**Pass 2 — Near duplicates:** token **3-shingling** + **Jaccard similarity**, blocked by `category`. Threshold **0.85**. Within each category block, a record is dropped if its Jaccard similarity to an already-retained record meets the threshold; the earlier record is the representative (recorded in `metadata.dedup_representative`).

### Tradeoffs

- **Blocking by category** reduces comparisons from O(n²) to O(Σ n_c²) and is safe because a true duplicate incident shares its failure class.
- **Threshold 0.85**: lower over-merges distinct scenarios that share boilerplate; higher misses light rewrites. Calibrated so injected near-dups (pronoun swap + one-token prefix, Jaccard ≈ 0.88–0.95) are caught while same-template/different-resource scenarios (Jaccard < 0.85) are preserved.
- Shingling+Jaccard is deterministic and dependency-free (no embeddings), keeping the result reproducible.

## Results

- Input records: **1872**
- Exact duplicates removed: **2**
- Near duplicates removed: **0**
- Output (unique) records: **1870**
- **Overall duplicate rate (removed/input):** 0.11%
- **Residual exact duplicates after dedup:** 0 (0.0000%)

