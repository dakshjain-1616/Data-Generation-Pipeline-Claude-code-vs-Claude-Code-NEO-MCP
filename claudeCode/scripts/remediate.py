#!/usr/bin/env python3
"""
remediate.py — Phase 9: Automated Remediation.

Consumes the Phase 8 gaps and the construction reserve pool and rebalances
category coverage using **difficulty-matched swaps**: each swap removes one
record of an over-represented category at difficulty d and inserts one reserve
record of an under-represented category at the *same* difficulty d. This drives
categories toward the 100/category target while keeping the 300/500/200
difficulty split EXACT (an invariant — asserted at the end).

Then assigns canonical, stable, sequential ids to the final 1,000 records,
preserving full provenance (original id + transformation history).

Outputs:
  dataset/benchmark_dataset.jsonl   (final, canonical ids)
  reports/remediation_report.md
  reports/metrics/coverage_final.json
"""
import sys
from collections import defaultdict

import common as C
import audit

DIFF_ORDER = {"easy": 0, "medium": 1, "hard": 2}


def rebalance(v1, reserve, target):
    selected = {r["id"]: r for r in v1}
    v1_idx = defaultdict(list)
    for r in v1:
        v1_idx[(r["category"], r["difficulty"])].append(r)
    reserve_idx = defaultdict(list)
    for r in reserve:
        reserve_idx[(r["category"], r["difficulty"])].append(r)

    counts = defaultdict(int)
    for r in v1:
        counts[r["category"]] += 1

    swaps = []
    guard = 0
    while guard < 5000:
        guard += 1
        over = max(C.CATEGORY_LIST, key=lambda c: counts[c] - target)
        under = min(C.CATEGORY_LIST, key=lambda c: counts[c] - target)
        if counts[over] - target <= 0 or counts[under] - target >= 0:
            break  # balanced
        # pick a difficulty present in both over's selection and under's reserve
        diffs = sorted(C.DIFFICULTIES, key=lambda d: -len(v1_idx[(over, d)]))
        done = False
        for d in diffs:
            if v1_idx[(over, d)] and reserve_idx[(under, d)]:
                rem = v1_idx[(over, d)].pop()
                add = reserve_idx[(under, d)].pop()
                if rem["id"] not in selected:
                    continue
                del selected[rem["id"]]
                C.add_trace(add, "remediate", "added_supplement",
                            f"{under}/{d} replacing {over}")
                add.setdefault("metadata", {})["construction"]["selected_in"] = "remediation"
                selected[add["id"]] = add
                counts[over] -= 1
                counts[under] += 1
                swaps.append({"removed": rem["id"], "removed_cat": over,
                              "added": add["id"], "added_cat": under, "difficulty": d})
                done = True
                break
        if not done:
            # no shared-difficulty swap available for the extreme pair; stop
            break

    final = list(selected.values())
    for r in final:
        if r["source_trace"]["transformation_history"][-1]["stage"] != "remediate":
            C.add_trace(r, "remediate", "retained")
    return final, swaps, dict(counts)


def assign_canonical_ids(records):
    records.sort(key=lambda r: (r["category"], DIFF_ORDER[r["difficulty"]],
                                r["id"]))
    for i, r in enumerate(records, 1):
        cid = f"BENCH-{i:05d}"
        r["source_trace"]["original_id"] = r["id"]
        r["id"] = cid
        r["metadata"]["construction"]["canonical_rank"] = i
    return records


def main():
    cfg = C.CONFIG
    target = cfg["targets"]["final_records"] // cfg["targets"]["categories"]
    v1 = C.read_jsonl(C.p("dataset", "benchmark_dataset.v1.jsonl"))
    reserve = C.read_jsonl(C.p("data", "reserve_pool.jsonl"))

    before_cov = audit.compute_coverage(v1)
    before_cat = dict(before_cov["by_category"])

    final, swaps, after_cat = rebalance(v1, reserve, target)
    assert len(final) == cfg["targets"]["final_records"], len(final)

    final = assign_canonical_ids(final)
    after_cov = audit.compute_coverage(final)
    after_gaps, bands = audit.detect_gaps(after_cov)

    # difficulty invariant must hold
    assert after_cov["difficulty_exact_compliance"], after_cov["by_difficulty"]

    C.write_jsonl(C.p("dataset", "benchmark_dataset.jsonl"), final)
    C.write_json(C.p("reports", "metrics", "coverage_final.json"),
                 {"coverage": after_cov, "gaps": after_gaps, "bands": bands})

    report = _report(before_cat, after_cat, swaps, before_cov, after_cov,
                     after_gaps, bands, target)
    C.write_text(C.p("reports", "remediation_report.md"), report)
    print(f"[remediate] swaps={len(swaps)} final={len(final)} "
          f"cats(min/max)={after_cov['category_stats']['min']}/"
          f"{after_cov['category_stats']['max']} "
          f"diff_exact={after_cov['difficulty_exact_compliance']} "
          f"residual_gaps={len(after_gaps)}")


def _report(before, after, swaps, bcov, acov, gaps, bands, target):
    L = []; A = L.append
    A("# Remediation Report — Phase 9\n")
    A(f"_Run date: {C.RUN_DATE} · target/category: {target} · "
      f"band {bands['lo']:.0f}–{bands['hi']:.0f}_\n")
    A("## Strategy\n")
    A("**Difficulty-matched category swaps.** For each swap, a record from an "
      "over-represented category (at difficulty *d*) is removed and a reserve-pool "
      "record from an under-represented category (also at difficulty *d*) is "
      "inserted. This is a targeted-supplementation + rebalancing action that "
      "**preserves the exact 300/500/200 difficulty split as an invariant** while "
      "moving category coverage toward the target.\n")
    A(f"- Total swaps applied: **{len(swaps)}**")
    A(f"- Source of supplements: construction **reserve pool** "
      f"(unused unique records, fully cleaned + deduped + classified)\n")
    A("## Category balance — before / after\n")
    A("| Category | Before | After | Δ |\n|---|---|---|---|")
    for c in C.CATEGORY_LIST:
        b, a = before.get(c, 0), after.get(c, 0)
        A(f"| {c} | {b} | {a} | {a-b:+d} |")
    A("")
    A("### Category dispersion\n")
    A(f"- coeff-of-variation: **{bcov['category_stats']['coeff_variation']} → "
      f"{acov['category_stats']['coeff_variation']}**")
    A(f"- min/max per category: **{bcov['category_stats']['min']}/"
      f"{bcov['category_stats']['max']} → {acov['category_stats']['min']}/"
      f"{acov['category_stats']['max']}**\n")
    A("## Difficulty invariant\n")
    A(f"- before: {bcov['by_difficulty']} · after: {acov['by_difficulty']} · "
      f"**exact compliance preserved: {acov['difficulty_exact_compliance']}**\n")
    A("## Other diversity (after)\n")
    A(f"- unique tools: {acov['unique_tools']} · unique root causes: "
      f"{acov['unique_root_causes']} · unique scenarios: {acov['unique_scenarios']} · "
      f"source entropy: {acov['source_entropy_bits']} bits\n")
    if swaps:
        A("## Sample swaps\n")
        A("| Removed (cat) | Added (cat) | difficulty |\n|---|---|---|")
        for s in swaps[:12]:
            A(f"| {s['removed']} ({s['removed_cat']}) | {s['added']} "
              f"({s['added_cat']}) | {s['difficulty']} |")
        A("")
    A("## Residual gaps after remediation\n")
    if not gaps:
        A("- **None.** All categories within band; difficulty exact; diversity "
          "thresholds met.\n")
    else:
        for g in gaps:
            A(f"- `{g['type']}` on `{g['subject']}` ({g['severity']}): {g['evidence']} "
              f"— _accepted residual; see governance review._")
        A("")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
