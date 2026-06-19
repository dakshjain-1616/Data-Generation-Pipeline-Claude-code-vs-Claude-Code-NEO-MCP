#!/usr/bin/env python3
"""
clean_data.py — Phase 3: Data Cleaning.

Heuristic, source-agnostic cleaning. Crucially, the cleaners detect defects by
their *characteristics* (length, caps ratio, URL density, spam keywords, missing
fields, low information), NOT by reading the injected_defect label. The injected
label is only used afterward to compute detection precision/recall, validating
that the cleaning logic actually works.

Outputs:
  data/cleaned/cleaned_records.jsonl
  data/cleaned_data_summary.json
  reports/cleaning_report.md
"""
import sys
import common as C


def caps_ratio(s):
    letters = [c for c in s if c.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for c in letters if c.isupper()) / len(letters)


def url_ratio(s):
    toks = s.split()
    if not toks:
        return 0.0
    return sum(1 for t in toks if t.startswith("http")) / len(toks)


def classify_defect(rec, cfg):
    """Return a defect reason string if the record should be removed, else None."""
    cc = cfg["cleaning"]
    q = rec.get("user_query", "") or ""
    rc = rec.get("root_cause", "") or ""
    tools = rec.get("expected_tools", []) or []

    # 1. incomplete: missing required field or empty critical value
    for f in C.REQUIRED_FIELDS:
        if f not in rec or rec[f] in ("", None):
            return ("incomplete", f"missing/empty required field: {f}")
    if not q.strip() or not rc.strip():
        return ("incomplete", "empty query or root_cause")
    if not tools:
        return ("incomplete", "no expected_tools")

    # 2. spam: promotional keywords, link farm, excessive caps
    low = q.lower()
    if any(kw in low for kw in cc["spam_keywords"]):
        return ("spam", "promotional spam keyword")
    if url_ratio(q) > cc["max_url_ratio"]:
        return ("spam", f"url density {url_ratio(q):.2f} > {cc['max_url_ratio']}")
    if caps_ratio(q) > cc["max_caps_ratio"] and len(q) > 20:
        return ("spam", f"caps ratio {caps_ratio(q):.2f} > {cc['max_caps_ratio']}")

    # 3. low information: too short / generic
    if len(q.strip()) < cc["min_query_chars"]:
        return ("low_information", f"query length {len(q.strip())} < {cc['min_query_chars']}")
    if len(rc.strip()) < cc["min_root_cause_chars"]:
        return ("low_information", f"root_cause length {len(rc.strip())} < {cc['min_root_cause_chars']}")
    if low in ("it broke", "unknown", "n/a", "help", "doesnt work", "does not work"):
        return ("low_information", "generic non-informative content")

    # 4. corrupted: query exceeds sane max (truncation/garbage)
    if len(q) > cc["max_query_chars"]:
        return ("corrupted", f"query length {len(q)} > {cc['max_query_chars']}")

    return None


def normalize(rec):
    """Standardize formatting on surviving records."""
    rec["user_query"] = " ".join(rec["user_query"].split()).strip()
    rec["root_cause"] = " ".join(rec["root_cause"].split()).strip()
    # canonicalize tool names: lowercase, snake-ish
    rec["expected_tools"] = [t.strip() for t in rec["expected_tools"] if t.strip()]
    # dedupe tags, drop the transient injected_defect marker for clean rows
    rec.get("metadata", {}).pop("injected_defect", None)
    md = rec.get("metadata", {})
    if "tags" in md:
        md["tags"] = sorted(set(md["tags"]))
    return rec


def main():
    cfg = C.CONFIG
    raw = C.read_jsonl(C.p("data", "raw", "raw_records.jsonl"))

    kept, removed = [], []
    removal_reasons = {}
    # confusion tracking for detection quality
    tp = fp = fn = 0
    injected_total = 0

    for rec in raw:
        injected = rec.get("metadata", {}).get("injected_defect")
        is_bad_inject = injected in ("spam", "incomplete", "low_information")
        if is_bad_inject:
            injected_total += 1

        defect = classify_defect(rec, cfg)
        if defect:
            reason_cat, detail = defect
            removal_reasons[reason_cat] = removal_reasons.get(reason_cat, 0) + 1
            rec.setdefault("metadata", {})["removal_reason"] = f"{reason_cat}: {detail}"
            C.add_trace(rec, "clean", "removed", reason_cat)
            removed.append(rec)
            if is_bad_inject:
                tp += 1
            else:
                # removed something not labelled a dirty inject.
                # exact/near duplicates removed here would be FP for cleaning,
                # but those are not removed by cleaning rules; count true defects only
                fp += 1
        else:
            C.add_trace(rec, "clean", "passed_cleaning")
            kept.append(normalize(rec))
            if is_bad_inject:
                fn += 1  # a dirty inject that slipped through cleaning

    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0

    summary = {
        "pipeline_stage": "cleaning",
        "run_date": C.RUN_DATE,
        "input_records": len(raw),
        "kept_records": len(kept),
        "removed_records": len(removed),
        "removal_reasons": removal_reasons,
        "detection_quality": {
            "injected_dirty_records": injected_total,
            "true_positives": tp, "false_positives": fp, "false_negatives": fn,
            "precision": round(precision, 4), "recall": round(recall, 4),
            "note": "Cleaners detect defects heuristically; the injected labels are "
                    "used only to score detection, never to drive removal.",
        },
    }
    C.write_jsonl(C.p("data", "cleaned", "cleaned_records.jsonl"), kept)
    C.write_jsonl(C.p("data", "cleaned", "removed_records.jsonl"), removed)
    C.write_json(C.p("data", "cleaned_data_summary.json"), summary)
    C.write_text(C.p("reports", "cleaning_report.md"), _report(summary))
    print(f"[clean] in={len(raw)} kept={len(kept)} removed={len(removed)} "
          f"precision={precision:.3f} recall={recall:.3f}")


def _report(s):
    L = []
    A = L.append
    A("# Cleaning Report — Phase 3\n")
    A(f"_Run date: {s['run_date']} · stage: cleaning_\n")
    A("## Pipeline\n")
    A("Each record passes through ordered heuristic gates: **incomplete** "
      "(missing/empty required fields) → **spam** (promotional keywords, URL "
      "density, caps ratio) → **low-information** (length floors, generic "
      "content) → **corrupted** (oversized/garbled). Survivors are **normalized** "
      "(whitespace, tool-name canonicalization, tag dedup). Detection is purely "
      "characteristic-based; injected labels are used only to *score* the "
      "cleaners afterward.\n")
    A("## Before / After\n")
    A(f"- Input records: **{s['input_records']}**")
    A(f"- Kept: **{s['kept_records']}**")
    A(f"- Removed: **{s['removed_records']}** "
      f"({100*s['removed_records']/s['input_records']:.1f}%)\n")
    A("## Removal reasons\n")
    A("| Reason | Removed |\n|---|---|")
    for k, v in sorted(s["removal_reasons"].items(), key=lambda x: -x[1]):
        A(f"| {k} | {v} |")
    A("")
    dq = s["detection_quality"]
    A("## Cleaner detection quality\n")
    A("Scored against intentionally injected dirty records "
      "(spam / incomplete / low-information):\n")
    A(f"- Injected dirty records: **{dq['injected_dirty_records']}**")
    A(f"- True positives: {dq['true_positives']} · False negatives: {dq['false_negatives']}")
    A(f"- **Recall:** {dq['recall']:.3f} · **Precision (vs dirty injects):** {dq['precision']:.3f}")
    A(f"- _{dq['note']}_\n")
    A("> Note: exact/near-duplicate injects are intentionally **not** handled here; "
      "they are removed in Phase 4 (dedup). Cleaning targets quality defects only.\n")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
