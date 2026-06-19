#!/usr/bin/env python3
"""
verify.py — Phase 10: Independent Verification.

Re-reads ONLY the final dataset JSONL and recomputes every constraint from
scratch. It deliberately does NOT read any precomputed report or metrics file —
the config thresholds are the single source of truth. Produces PASS/FAIL.

Checks:
  - schema validity (fields, types, enums, id uniqueness, provenance present)
  - exact duplicates (must be 0 / under max rate)
  - near-duplicate residual (independent recompute)
  - category balance (within tolerance band)
  - difficulty balance (exact 30/50/20)
  - coverage targets (size, all 10 categories)
  - tool diversity (unique tools >= threshold)
  - source diversity (unique sources >= threshold)

Outputs:
  reports/verification_report.md
  reports/metrics/verification.json
Exit code 0 if all PASS, else 1.
"""
import sys
import common as C

DATASET = "dataset/benchmark_dataset.jsonl"


def check_schema(records):
    errors = []
    ids = set()
    list_fields = ["expected_tools", "evaluation_criteria", "success_conditions"]
    for i, r in enumerate(records):
        for f in C.REQUIRED_FIELDS:
            if f not in r:
                errors.append(f"rec[{i}] missing field {f}")
        if r.get("category") not in C.CATEGORIES:
            errors.append(f"rec[{i}] bad category {r.get('category')}")
        if r.get("difficulty") not in C.DIFFICULTIES:
            errors.append(f"rec[{i}] bad difficulty {r.get('difficulty')}")
        for lf in list_fields:
            if not isinstance(r.get(lf), list) or not r.get(lf):
                errors.append(f"rec[{i}] {lf} not a non-empty list")
        for sf in ["user_query", "root_cause"]:
            if not isinstance(r.get(sf), str) or len(r.get(sf, "").strip()) < 10:
                errors.append(f"rec[{i}] {sf} too short/invalid")
        if not isinstance(r.get("metadata"), dict):
            errors.append(f"rec[{i}] metadata not dict")
        st = r.get("source_trace")
        if not isinstance(st, dict) or "source_type" not in st:
            errors.append(f"rec[{i}] source_trace invalid")
        elif not st.get("transformation_history"):
            errors.append(f"rec[{i}] empty transformation_history (no provenance)")
        elif "original_id" not in st:
            errors.append(f"rec[{i}] missing source_trace.original_id")
        rid = r.get("id")
        if rid in ids:
            errors.append(f"duplicate id {rid}")
        ids.add(rid)
    valid = len(records) - len({e.split("]")[0] for e in errors if e.startswith("rec[")})
    return {"total": len(records), "errors": errors[:25], "error_count": len(errors),
            "valid_records": valid, "passed": len(errors) == 0}


def check_exact_dups(records):
    seen = {}
    dups = []
    for r in records:
        h = C.content_hash(r)
        if h in seen:
            dups.append((r["id"], seen[h]))
        else:
            seen[h] = r["id"]
    rate = len(dups) / len(records)
    return {"exact_duplicates": len(dups), "rate": round(rate, 6),
            "max_allowed": C.CONFIG["thresholds"]["max_duplicate_rate"],
            "examples": dups[:5],
            "passed": rate <= C.CONFIG["thresholds"]["max_duplicate_rate"]}


def check_near_dups(records):
    k = C.CONFIG["dedup"]["shingle_size"]
    th = C.CONFIG["dedup"]["near_dup_jaccard_threshold"]
    blocks = {}
    for r in records:
        blocks.setdefault(r["category"], []).append(r)
    near = 0
    examples = []
    for recs in blocks.values():
        sigs = [(r, C.shingles(r["user_query"] + " " + r["root_cause"], k)) for r in recs]
        for a in range(len(sigs)):
            for b in range(a + 1, len(sigs)):
                j = C.jaccard(sigs[a][1], sigs[b][1])
                if j >= th:
                    near += 1
                    if len(examples) < 5:
                        examples.append((sigs[a][0]["id"], sigs[b][0]["id"], round(j, 3)))
    rate = near / len(records)
    return {"near_duplicate_pairs": near, "rate": round(rate, 6),
            "threshold": th, "examples": examples,
            "passed": rate <= C.CONFIG["thresholds"]["max_duplicate_rate"]}


def check_category_balance(records):
    tol = C.CONFIG["thresholds"]["category_balance_tolerance"]
    n = len(records)
    target = n / C.CONFIG["targets"]["categories"]
    lo, hi = target * (1 - tol), target * (1 + tol)
    counts = {c: 0 for c in C.CATEGORY_LIST}
    for r in records:
        counts[r["category"]] = counts.get(r["category"], 0) + 1
    out = {c: v for c, v in counts.items() if v < lo or v > hi}
    missing = [c for c in C.CATEGORY_LIST if c not in counts or counts[c] == 0]
    return {"counts": counts, "band": [round(lo, 1), round(hi, 1)],
            "out_of_band": out, "missing_categories": missing,
            "passed": not out and not missing}


def check_difficulty(records):
    n = len(records)
    dist = C.CONFIG["targets"]["difficulty_distribution"]
    target = {d: int(round(n * dist[d])) for d in C.DIFFICULTIES}
    counts = {d: 0 for d in C.DIFFICULTIES}
    for r in records:
        counts[r["difficulty"]] = counts.get(r["difficulty"], 0) + 1
    return {"counts": counts, "target": target,
            "passed": all(counts[d] == target[d] for d in C.DIFFICULTIES)}


def check_coverage_targets(records):
    n = len(records)
    cats = {r["category"] for r in records}
    return {"size": n, "size_target": C.CONFIG["targets"]["final_records"],
            "categories_present": len(cats),
            "categories_target": C.CONFIG["targets"]["categories"],
            "passed": n == C.CONFIG["targets"]["final_records"]
                      and len(cats) == C.CONFIG["targets"]["categories"]}


def check_tool_diversity(records):
    tools = set()
    for r in records:
        tools.update(r["expected_tools"])
    mn = C.CONFIG["thresholds"]["min_unique_tools"]
    return {"unique_tools": len(tools), "min_required": mn, "passed": len(tools) >= mn}


def check_source_diversity(records):
    srcs = {r["source_trace"]["source_type"] for r in records}
    mn = C.CONFIG["thresholds"]["min_unique_sources"]
    return {"unique_sources": len(srcs), "min_required": mn, "passed": len(srcs) >= mn}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=DATASET)
    ap.add_argument("--label", default="benchmark_dataset")
    ap.add_argument("--report", default=C.p("reports", "verification_report.md"))
    ap.add_argument("--metrics", default=C.p("reports", "metrics", "verification.json"))
    args = ap.parse_args()
    path = args.input if args.input.startswith("/") else C.p(args.input)
    records = C.read_jsonl(path)
    results = {
        "schema_validity": check_schema(records),
        "exact_duplicates": check_exact_dups(records),
        "near_duplicates": check_near_dups(records),
        "category_balance": check_category_balance(records),
        "difficulty_balance": check_difficulty(records),
        "coverage_targets": check_coverage_targets(records),
        "tool_diversity": check_tool_diversity(records),
        "source_diversity": check_source_diversity(records),
    }
    all_pass = all(v["passed"] for v in results.values())
    C.write_json(args.metrics, {"all_pass": all_pass, "label": args.label,
                                "results": results})
    C.write_text(args.report, _report(results, all_pass, len(records)))
    print(f"[verify:{args.label}] overall={'PASS' if all_pass else 'FAIL'}")
    for k, v in results.items():
        print(f"    {'PASS' if v['passed'] else 'FAIL'}  {k}")
    return 0 if all_pass else 1


def _report(results, all_pass, n):
    L = []; A = L.append
    A("# Verification Report — Phase 10\n")
    A(f"_Run date: {C.RUN_DATE} · records re-read independently: {n}_\n")
    A("> This stage re-reads **only** `dataset/benchmark_dataset.jsonl` and "
      "recomputes every metric from scratch against the thresholds in "
      "`scripts/pipeline_config.json`. It does not read any report or precomputed "
      "metrics file.\n")
    A(f"## Overall: {'✅ PASS' if all_pass else '❌ FAIL'}\n")
    A("| Check | Result | Detail |\n|---|---|---|")
    A(f"| schema validity | {_b(results['schema_validity']['passed'])} | "
      f"{results['schema_validity']['valid_records']}/{results['schema_validity']['total']} valid, "
      f"{results['schema_validity']['error_count']} errors |")
    ed = results["exact_duplicates"]
    A(f"| exact duplicates | {_b(ed['passed'])} | {ed['exact_duplicates']} dups "
      f"(rate {ed['rate']}, max {ed['max_allowed']}) |")
    nd = results["near_duplicates"]
    A(f"| near duplicates | {_b(nd['passed'])} | {nd['near_duplicate_pairs']} pairs "
      f"≥{nd['threshold']} (rate {nd['rate']}) |")
    cb = results["category_balance"]
    A(f"| category balance | {_b(cb['passed'])} | band {cb['band']}, "
      f"out-of-band: {cb['out_of_band'] or 'none'} |")
    db = results["difficulty_balance"]
    A(f"| difficulty balance | {_b(db['passed'])} | {db['counts']} vs {db['target']} |")
    ct = results["coverage_targets"]
    A(f"| coverage targets | {_b(ct['passed'])} | size {ct['size']}/{ct['size_target']}, "
      f"cats {ct['categories_present']}/{ct['categories_target']} |")
    td = results["tool_diversity"]
    A(f"| tool diversity | {_b(td['passed'])} | {td['unique_tools']} unique "
      f"(min {td['min_required']}) |")
    sd = results["source_diversity"]
    A(f"| source diversity | {_b(sd['passed'])} | {sd['unique_sources']} unique "
      f"(min {sd['min_required']}) |")
    A("")
    A("## Detail\n")
    A("### Category counts\n```\n" +
      "\n".join(f"{c:38s} {n}" for c, n in sorted(cb["counts"].items())) + "\n```\n")
    if results["schema_validity"]["errors"]:
        A("### Schema errors (first 25)\n```\n" +
          "\n".join(results["schema_validity"]["errors"]) + "\n```\n")
    return "\n".join(L) + "\n"


def _b(ok):
    return "✅ PASS" if ok else "❌ FAIL"


if __name__ == "__main__":
    sys.exit(main())
