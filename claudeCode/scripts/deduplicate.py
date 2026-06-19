#!/usr/bin/env python3
"""
deduplicate.py — Phase 4: Deduplication.

Two passes:
  1. Exact duplicates: SHA1 over normalized(user_query + root_cause). O(n).
  2. Near duplicates: token 3-shingling + Jaccard similarity, blocked by category
     to keep it tractable (O(sum n_c^2) instead of O(n^2)). Threshold 0.85.

Methodology / tradeoffs (also in dedup_report.md):
  * Shingling+Jaccard is deterministic, dependency-free, and interpretable.
  * Blocking by category is safe here: a near-duplicate incident is, by
    construction, the same failure class — cross-category pairs are not true dups.
  * Threshold 0.85 balances recall (catch reworded reposts) vs precision (keep
    distinct scenarios that merely share boilerplate). Lower → over-merges
    distinct scenarios; higher → misses light rewrites. Chosen from the injected
    near-dup edits (single-token prefix + pronoun swap ⇒ Jaccard ≈ 0.88–0.95).

Outputs:
  data/deduped/deduped_records.jsonl
  data/deduped/dedup_state.json
  reports/dedup_report.md
"""
import sys
import common as C


def exact_pass(records):
    seen = {}
    kept, removed = [], []
    for r in records:
        h = C.content_hash(r)
        if h in seen:
            r.setdefault("metadata", {})["dedup_removed_as"] = "exact_duplicate"
            r["metadata"]["dedup_representative"] = seen[h]
            C.add_trace(r, "dedup", "removed_exact_duplicate", seen[h])
            removed.append(r)
        else:
            seen[h] = r["id"]
            kept.append(r)
    return kept, removed


def near_pass(records, k, threshold):
    # block by category
    blocks = {}
    for r in records:
        blocks.setdefault(r["category"], []).append(r)

    kept, removed = [], []
    pair_examples = []
    for cat, recs in blocks.items():
        sigs = [(r, C.shingles(r["user_query"] + " " + r["root_cause"], k)) for r in recs]
        retained = []  # list of (record, shingles)
        for r, sh in sigs:
            dup_of = None
            best = 0.0
            for r2, sh2 in retained:
                j = C.jaccard(sh, sh2)
                if j >= threshold and j > best:
                    best = j
                    dup_of = r2["id"]
            if dup_of is not None:
                r.setdefault("metadata", {})["dedup_removed_as"] = "near_duplicate"
                r["metadata"]["dedup_representative"] = dup_of
                r["metadata"]["dedup_similarity"] = round(best, 3)
                C.add_trace(r, "dedup", "removed_near_duplicate",
                            f"{dup_of}@{best:.3f}")
                removed.append(r)
                if len(pair_examples) < 12:
                    pair_examples.append({"removed": r["id"], "kept": dup_of,
                                          "similarity": round(best, 3),
                                          "category": cat})
            else:
                retained.append((r, sh))
                kept.append(r)
    return kept, removed, pair_examples


def main():
    cfg = C.CONFIG["dedup"]
    records = C.read_jsonl(C.p("data", "cleaned", "cleaned_records.jsonl"))
    n_in = len(records)

    after_exact, exact_removed = exact_pass(records)
    after_near, near_removed, pair_examples = near_pass(
        after_exact, cfg["shingle_size"], cfg["near_dup_jaccard_threshold"])

    for r in after_near:
        C.add_trace(r, "dedup", "kept_unique")

    final_dupe_rate = 0.0  # by construction zero remaining exact dups; verified below
    # independent re-check of residual exact duplicates
    residual_hashes = {}
    residual = 0
    for r in after_near:
        h = C.content_hash(r)
        residual += 1 if h in residual_hashes else 0
        residual_hashes[h] = True

    state = {
        "pipeline_stage": "dedup",
        "run_date": C.RUN_DATE,
        "input_records": n_in,
        "exact_duplicates_removed": len(exact_removed),
        "near_duplicates_removed": len(near_removed),
        "output_records": len(after_near),
        "residual_exact_duplicates": residual,
        "final_duplicate_rate": round((len(exact_removed) + len(near_removed)) / n_in, 4),
        "residual_duplicate_rate": round(residual / max(1, len(after_near)), 6),
        "config": {"shingle_size": cfg["shingle_size"],
                   "near_dup_jaccard_threshold": cfg["near_dup_jaccard_threshold"],
                   "block_by": cfg["block_by"]},
        "near_dup_pair_examples": pair_examples,
    }
    C.write_jsonl(C.p("data", "deduped", "deduped_records.jsonl"), after_near)
    C.write_jsonl(C.p("data", "deduped", "removed_duplicates.jsonl"),
                  exact_removed + near_removed)
    C.write_json(C.p("data", "deduped", "dedup_state.json"), state)
    C.write_text(C.p("reports", "dedup_report.md"), _report(state))
    print(f"[dedup] in={n_in} exact={len(exact_removed)} near={len(near_removed)} "
          f"out={len(after_near)} residual_exact={residual}")


def _report(s):
    L = []
    A = L.append
    A("# Deduplication Report — Phase 4\n")
    A(f"_Run date: {s['run_date']} · stage: dedup_\n")
    A("## Methodology\n")
    A("**Pass 1 — Exact duplicates:** SHA1 over `normalize(user_query + root_cause)`. "
      "First occurrence is the representative; subsequent identical records are dropped.\n")
    A("**Pass 2 — Near duplicates:** token **3-shingling** + **Jaccard similarity**, "
      f"blocked by `category`. Threshold **{s['config']['near_dup_jaccard_threshold']}**. "
      "Within each category block, a record is dropped if its Jaccard similarity to an "
      "already-retained record meets the threshold; the earlier record is the "
      "representative (recorded in `metadata.dedup_representative`).\n")
    A("### Tradeoffs\n")
    A("- **Blocking by category** reduces comparisons from O(n²) to O(Σ n_c²) and is "
      "safe because a true duplicate incident shares its failure class.\n"
      "- **Threshold 0.85**: lower over-merges distinct scenarios that share "
      "boilerplate; higher misses light rewrites. Calibrated so injected near-dups "
      "(pronoun swap + one-token prefix, Jaccard ≈ 0.88–0.95) are caught while "
      "same-template/different-resource scenarios (Jaccard < 0.85) are preserved.\n"
      "- Shingling+Jaccard is deterministic and dependency-free (no embeddings), "
      "keeping the result reproducible.\n")
    A("## Results\n")
    A(f"- Input records: **{s['input_records']}**")
    A(f"- Exact duplicates removed: **{s['exact_duplicates_removed']}**")
    A(f"- Near duplicates removed: **{s['near_duplicates_removed']}**")
    A(f"- Output (unique) records: **{s['output_records']}**")
    A(f"- **Overall duplicate rate (removed/input):** {100*s['final_duplicate_rate']:.2f}%")
    A(f"- **Residual exact duplicates after dedup:** {s['residual_exact_duplicates']} "
      f"({100*s['residual_duplicate_rate']:.4f}%)\n")
    if s["near_dup_pair_examples"]:
        A("## Sample near-duplicate pairs\n")
        A("| Removed id | Representative id | Similarity | Category |\n|---|---|---|---|")
        for e in s["near_dup_pair_examples"]:
            A(f"| {e['removed']} | {e['kept']} | {e['similarity']} | {e['category']} |")
        A("")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
