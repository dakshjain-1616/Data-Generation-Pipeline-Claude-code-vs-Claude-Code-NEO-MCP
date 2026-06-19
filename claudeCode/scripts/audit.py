#!/usr/bin/env python3
"""
audit.py — Phase 7 (Coverage Analysis) + Phase 8 (Gap Detection).

Recomputes coverage metrics directly from a dataset JSONL (no precomputed
inputs) and derives gaps with evidence / impact / remediation.

Usage:
  python3 audit.py --input dataset/benchmark_dataset.v1.jsonl --label v1

Outputs:
  reports/coverage_report.md
  reports/gap_analysis.md
  reports/metrics/coverage_<label>.json
"""
import argparse
import math
import sys
import common as C


def _entropy(counts):
    total = sum(counts.values())
    if total == 0:
        return 0.0
    h = 0.0
    for v in counts.values():
        if v > 0:
            pr = v / total
            h -= pr * math.log(pr, 2)
    return h


def compute_coverage(records):
    cfg = C.CONFIG
    n = len(records)
    by_cat, by_diff, by_src = {}, {}, {}
    tool_freq, tech_freq = {}, {}
    root_causes, scenarios = set(), set()
    for r in records:
        by_cat[r["category"]] = by_cat.get(r["category"], 0) + 1
        by_diff[r["difficulty"]] = by_diff.get(r["difficulty"], 0) + 1
        st = r["source_trace"]["source_type"]
        by_src[st] = by_src.get(st, 0) + 1
        for t in r["expected_tools"]:
            tool_freq[t] = tool_freq.get(t, 0) + 1
        tech = r["metadata"].get("technology", "?")
        tech_freq[tech] = tech_freq.get(tech, 0) + 1
        root_causes.add(C.normalize_text(r["root_cause"]))
        scenarios.add((r["category"], r["metadata"].get("technology"),
                       r["metadata"].get("resource")))

    # category statistics
    cat_counts = [by_cat.get(c, 0) for c in C.CATEGORY_LIST]
    mean = sum(cat_counts) / len(cat_counts)
    var = sum((x - mean) ** 2 for x in cat_counts) / len(cat_counts)
    std = math.sqrt(var)
    cv = std / mean if mean else 0.0

    # difficulty target compliance
    target = cfg["targets"]["difficulty_distribution"]
    diff_target = {d: int(round(n * target[d])) for d in C.DIFFICULTIES}
    diff_exact = all(by_diff.get(d, 0) == diff_target[d] for d in C.DIFFICULTIES)

    return {
        "records": n,
        "by_category": by_cat,
        "category_stats": {"mean": round(mean, 2), "variance": round(var, 2),
                           "std": round(std, 2), "coeff_variation": round(cv, 4),
                           "min": min(cat_counts), "max": max(cat_counts)},
        "by_difficulty": by_diff,
        "difficulty_target": diff_target,
        "difficulty_exact_compliance": diff_exact,
        "by_source_type": by_src,
        "source_entropy_bits": round(_entropy(by_src), 3),
        "unique_tools": len(tool_freq),
        "tool_frequency": dict(sorted(tool_freq.items(), key=lambda x: -x[1])),
        "tool_entropy_bits": round(_entropy(tool_freq), 3),
        "unique_technologies": len(tech_freq),
        "unique_root_causes": len(root_causes),
        "unique_scenarios": len(scenarios),
        "root_cause_diversity_ratio": round(len(root_causes) / n, 4),
    }


def detect_gaps(cov):
    cfg = C.CONFIG
    th = cfg["thresholds"]
    tol = th["category_balance_tolerance"]
    n = cov["records"]
    target_per_cat = n / cfg["targets"]["categories"]
    lo = target_per_cat * (1 - tol)
    hi = target_per_cat * (1 + tol)
    gaps = []

    # 1. weak / overrepresented categories
    for c in C.CATEGORY_LIST:
        cnt = cov["by_category"].get(c, 0)
        if cnt < lo:
            gaps.append({
                "type": "weak_category", "subject": c, "severity": "high",
                "evidence": f"count={cnt} < lower band {lo:.0f} "
                            f"(target {target_per_cat:.0f} ±{int(tol*100)}%)",
                "impact": "Under-sampled failure class ⇒ evaluation under-tests this "
                          "behaviour; benchmark scores biased toward better-covered classes.",
                "remediation": f"Supplement +{int(round(target_per_cat - cnt))} '{c}' "
                               "records from reserve pool (difficulty-matched swaps).",
            })
        elif cnt > hi:
            gaps.append({
                "type": "overrepresented_category", "subject": c, "severity": "medium",
                "evidence": f"count={cnt} > upper band {hi:.0f} "
                            f"(target {target_per_cat:.0f} ±{int(tol*100)}%)",
                "impact": "Over-weights this class; inflates its influence on aggregate "
                          "metrics and crowds out scarce classes.",
                "remediation": f"Down-sample {int(round(cnt - target_per_cat))} '{c}' "
                               "records via difficulty-matched swaps into weak categories.",
            })

    # 2. difficulty non-compliance
    if not cov["difficulty_exact_compliance"]:
        gaps.append({
            "type": "difficulty_noncompliance", "subject": "difficulty", "severity": "high",
            "evidence": f"actual={cov['by_difficulty']} target={cov['difficulty_target']}",
            "impact": "Difficulty mix deviates from the 30/50/20 contract.",
            "remediation": "Re-quota difficulty buckets during construction/remediation.",
        })

    # 3. tool diversity
    if cov["unique_tools"] < th["min_unique_tools"]:
        gaps.append({
            "type": "low_tool_diversity", "subject": "expected_tools", "severity": "medium",
            "evidence": f"unique_tools={cov['unique_tools']} < min {th['min_unique_tools']}",
            "impact": "Narrow tool surface ⇒ benchmark over-fits to a few tools.",
            "remediation": "Broaden expected_tools sampling across category tool pools.",
        })

    # 4. source diversity
    if cov["by_source_type"] and len(cov["by_source_type"]) < th["min_unique_sources"]:
        gaps.append({
            "type": "low_source_diversity", "subject": "source_type", "severity": "medium",
            "evidence": f"unique_sources={len(cov['by_source_type'])} < min {th['min_unique_sources']}",
            "impact": "Source monoculture ⇒ source bias in scenarios.",
            "remediation": "Expand collection across additional source adapters.",
        })

    # 5. underrepresented sources (any source < 3% share)
    for s, cnt in cov["by_source_type"].items():
        share = cnt / n
        if share < 0.03:
            gaps.append({
                "type": "underrepresented_source", "subject": s, "severity": "low",
                "evidence": f"share={share*100:.1f}% (<3%)",
                "impact": "Thin representation from this source type.",
                "remediation": f"Increase collection weight for '{s}'.",
            })

    # 6. root-cause diversity
    if cov["unique_root_causes"] < th["min_unique_root_causes"]:
        gaps.append({
            "type": "low_root_cause_diversity", "subject": "root_cause", "severity": "medium",
            "evidence": f"unique_root_causes={cov['unique_root_causes']} < min {th['min_unique_root_causes']}",
            "impact": "Repetitive failure descriptions reduce scenario richness.",
            "remediation": "Expand template/parameter space in synthesis.",
        })

    return gaps, {"target_per_cat": target_per_cat, "lo": lo, "hi": hi}


def _coverage_report(cov, label):
    L = []; A = L.append
    A(f"# Coverage Report — Phase 7  ({label})\n")
    A(f"_Run date: {C.RUN_DATE} · dataset: `{label}` · records: {cov['records']}_\n")
    A("> This coverage analysis runs on the **constructed candidate** and feeds "
      "Phase 8 gap detection and Phase 9 remediation. Authoritative post-remediation "
      "coverage + PASS/FAIL is in `verification_report.md`.\n")
    cs = cov["category_stats"]
    A("## Category coverage\n")
    A(f"- mean={cs['mean']} · std={cs['std']} · variance={cs['variance']} · "
      f"coeff-of-variation={cs['coeff_variation']} · min={cs['min']} · max={cs['max']}\n")
    A("| Category | Count |\n|---|---|")
    for c in C.CATEGORY_LIST:
        A(f"| {c} | {cov['by_category'].get(c,0)} |")
    A("")
    A("## Difficulty coverage\n")
    A(f"- **Exact compliance with 30/50/20:** {'YES' if cov['difficulty_exact_compliance'] else 'NO'}\n")
    A("| Difficulty | Actual | Target |\n|---|---|---|")
    for d in C.DIFFICULTIES:
        A(f"| {d} | {cov['by_difficulty'].get(d,0)} | {cov['difficulty_target'][d]} |")
    A("")
    A("## Tool coverage\n")
    A(f"- unique tools: **{cov['unique_tools']}** · tool entropy: "
      f"{cov['tool_entropy_bits']} bits\n")
    A("| Tool | Frequency |\n|---|---|")
    for t, f in list(cov["tool_frequency"].items())[:15]:
        A(f"| {t} | {f} |")
    A("\n_(top 15 of {} tools)_\n".format(cov["unique_tools"]))
    A("## Source coverage\n")
    A(f"- unique source types: **{len(cov['by_source_type'])}** · entropy: "
      f"{cov['source_entropy_bits']} bits\n")
    A("| Source type | Count |\n|---|---|")
    for s, c in sorted(cov["by_source_type"].items(), key=lambda x: -x[1]):
        A(f"| {s} | {c} |")
    A("")
    A("## Failure coverage\n")
    A(f"- unique root causes: **{cov['unique_root_causes']}** "
      f"(diversity ratio {cov['root_cause_diversity_ratio']})")
    A(f"- unique scenarios (category×tech×resource): **{cov['unique_scenarios']}**")
    A(f"- unique technologies represented: **{cov['unique_technologies']}**\n")
    return "\n".join(L) + "\n"


def _gap_report(cov, gaps, bands, label):
    L = []; A = L.append
    A(f"# Gap Analysis — Phase 8  ({label})\n")
    A(f"_Run date: {C.RUN_DATE} · dataset: `{label}` · gaps found: {len(gaps)}_\n")
    A(f"Category balance band: **{bands['lo']:.0f}–{bands['hi']:.0f}** "
      f"(target {bands['target_per_cat']:.0f} ± "
      f"{int(C.CONFIG['thresholds']['category_balance_tolerance']*100)}%).\n")
    if not gaps:
        A("**No gaps detected.** All categories within band; difficulty exact; "
          "tool/source/root-cause diversity above thresholds.\n")
        return "\n".join(L) + "\n"
    sev_order = {"high": 0, "medium": 1, "low": 2}
    for i, g in enumerate(sorted(gaps, key=lambda x: sev_order[x["severity"]]), 1):
        A(f"## Gap {i}: {g['type']} — `{g['subject']}`  _(severity: {g['severity']})_\n")
        A(f"- **Evidence:** {g['evidence']}")
        A(f"- **Impact:** {g['impact']}")
        A(f"- **Recommended remediation:** {g['remediation']}\n")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--label", default="dataset")
    ap.add_argument("--coverage-out", default=C.p("reports", "coverage_report.md"))
    ap.add_argument("--gap-out", default=C.p("reports", "gap_analysis.md"))
    args = ap.parse_args()

    records = C.read_jsonl(C.p(args.input) if not args.input.startswith("/") else args.input)
    cov = compute_coverage(records)
    gaps, bands = detect_gaps(cov)

    C.write_json(C.p("reports", "metrics", f"coverage_{args.label}.json"),
                 {"coverage": cov, "gaps": gaps, "bands": bands})
    C.write_text(args.coverage_out, _coverage_report(cov, args.label))
    C.write_text(args.gap_out, _gap_report(cov, gaps, bands, args.label))
    print(f"[audit:{args.label}] records={cov['records']} cats(min/max)="
          f"{cov['category_stats']['min']}/{cov['category_stats']['max']} "
          f"diff_exact={cov['difficulty_exact_compliance']} "
          f"unique_tools={cov['unique_tools']} gaps={len(gaps)}")


if __name__ == "__main__":
    sys.exit(main())
