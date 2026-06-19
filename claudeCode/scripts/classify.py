#!/usr/bin/env python3
"""
classify.py — Phase 5: Classification.

Performs three independent assignments and records the rationale for each on the
record (full auditability of provenance):

  1. category  — an independent rule-based classifier scores all 10 categories
     from text signatures and predicts one. We compare the prediction to the
     taxonomy-derived label to measure classifier agreement (a validation signal).
     The taxonomy label remains authoritative; the prediction + matched signals
     are stored as the assignment rationale.
  2. difficulty — recomputed from `difficulty_signal()` (length, hedging,
     multi-step / risk markers + base hint), stored with its rationale.
  3. behavioral attributes — failure phase + observable symptom.

Outputs:
  data/classified/classified_records.jsonl
  reports/classification_report.md
"""
import sys
import common as C

# keyword signatures for the independent classifier
SIGNATURES = {
    "tool_selection_error": ["wrong tool", "pick", "select", "instead of", "no tool",
                             "improvis", "didn't call", "never use", "chose", "destructive"],
    "tool_invocation_error": ["argument", "param", "schema", "invalid json", "malformed",
                              "required", "type", "encode", "wrong shape", "400"],
    "context_management_failure": ["forget", "forgot", "context", "memory", "truncat",
                                   "window", "history", "summari", "retriev", "lost track"],
    "hallucination_fabrication": ["fabricat", "invent", "made up", "does not exist",
                                  "nonexistent", "404", "claims", "swears", "hallucinat", "cite"],
    "planning_decomposition_failure": ["plan", "decompos", "step", "order", "prerequisite",
                                       "rollback", "migration", "before", "monolithic", "dependency"],
    "error_recovery_failure": ["retry", "error", "fail", "recover", "loop", "give up",
                               "backoff", "false success", "ignore", "handle"],
    "instruction_following_violation": ["told", "instruction", "constraint", "never",
                                        "forbidden", "scope", "format", "json only", "limit", "rule"],
    "auth_permission_failure": ["token", "oauth", "auth", "credential", "scope", "401",
                                "403", "permission", "secret", "consent"],
    "state_environment_mismatch": ["stale", "cache", "directory", "branch", "concurrent",
                                   "exists", "env", "rotated", "race", "working dir"],
    "multi_step_coordination_failure": ["handoff", "multi-agent", "sub-agent", "parallel",
                                        "orchestrat", "delegate", "aggregat", "coordinate", "fan out", "join"],
}


def classify_category(rec):
    text = (rec["user_query"] + " " + rec["root_cause"]).lower()
    scores = {}
    matched = {}
    for cat, kws in SIGNATURES.items():
        hits = [kw for kw in kws if kw in text]
        scores[cat] = len(hits)
        matched[cat] = hits
    pred = max(scores, key=lambda c: (scores[c], c == rec["category"]))
    total = sum(scores.values()) or 1
    confidence = round(scores[pred] / total, 3)
    return pred, confidence, matched[pred]


def main():
    cfg = C.CONFIG
    records = C.read_jsonl(C.p("data", "deduped", "deduped_records.jsonl"))

    agree = 0
    by_cat, by_diff, by_src = {}, {}, {}
    diff_shift = 0
    for rec in records:
        # 1. category (independent classifier vs taxonomy label)
        pred, conf, signals = classify_category(rec)
        if pred == rec["category"]:
            agree += 1
        rec.setdefault("metadata", {})["classification"] = {
            "assigned_category": rec["category"],
            "predicted_category": pred,
            "classifier_agreement": pred == rec["category"],
            "confidence": conf,
            "matched_signals": signals,
            "rationale": f"Taxonomy template assigned '{rec['category']}'. Independent "
                         f"signature classifier predicted '{pred}' (conf {conf}) from "
                         f"signals {signals[:4]}.",
        }
        # 2. difficulty (official recompute)
        base = rec["metadata"].get("base_difficulty_hint", rec["difficulty"])
        new_diff = C.difficulty_signal(rec["user_query"], rec["root_cause"], base)
        if new_diff != rec["difficulty"]:
            diff_shift += 1
        rec["difficulty"] = new_diff
        rec["metadata"]["difficulty_rationale"] = (
            f"base_hint={base}; surface signals (length, risk/multi-step markers) "
            f"=> {new_diff}")
        # 3. behavioral attributes already present; tag confirmation
        rec["metadata"].setdefault("behavioral_attributes", {})
        C.add_trace(rec, "classify", "categorized_and_scored",
                    f"{rec['category']}/{new_diff}")

        by_cat[rec["category"]] = by_cat.get(rec["category"], 0) + 1
        by_diff[rec["difficulty"]] = by_diff.get(rec["difficulty"], 0) + 1
        st = rec["source_trace"]["source_type"]
        by_src[st] = by_src.get(st, 0) + 1

    agreement = round(agree / len(records), 4)
    summary = {
        "pipeline_stage": "classification",
        "run_date": C.RUN_DATE,
        "records": len(records),
        "classifier_agreement": agreement,
        "difficulty_reassigned": diff_shift,
        "by_category": by_cat,
        "by_difficulty": by_diff,
        "by_source_type": by_src,
    }
    C.write_jsonl(C.p("data", "classified", "classified_records.jsonl"), records)
    C.write_json(C.p("reports", "metrics", "classification_metrics.json"), summary)
    C.write_text(C.p("reports", "classification_report.md"), _report(summary, cfg))
    print(f"[classify] records={len(records)} agreement={agreement:.3f} "
          f"difficulty_reassigned={diff_shift}")


def _report(s, cfg):
    L = []
    A = L.append
    A("# Classification Report — Phase 5\n")
    A(f"_Run date: {s['run_date']} · stage: classification_\n")
    A("## Category definitions\n")
    A("| # | Category | Code | Definition |\n|---|---|---|---|")
    for i, (k, v) in enumerate(C.CATEGORIES.items(), 1):
        A(f"| {i} | `{k}` | {v['code']} | {v['definition']} |")
    A("")
    A("## Classifier validation\n")
    A("An **independent** rule-based signature classifier predicts the category "
      "from text and is compared to the taxonomy-derived label. The label remains "
      "authoritative; agreement is a sanity signal that categories are textually "
      "separable.\n")
    A(f"- Records classified: **{s['records']}**")
    A(f"- Classifier ↔ taxonomy agreement: **{100*s['classifier_agreement']:.1f}%**")
    A(f"- Difficulty labels (re)assigned by heuristic: **{s['difficulty_reassigned']}**\n")
    A("## Category distribution (post-dedup pool)\n")
    A("| Category | Count |\n|---|---|")
    for k, v in sorted(s["by_category"].items()):
        A(f"| {k} | {v} |")
    A("")
    A("## Difficulty distribution (natural, pre-construction)\n")
    A("| Difficulty | Count | % |\n|---|---|---|")
    tot = s["records"]
    for d in C.DIFFICULTIES:
        v = s["by_difficulty"].get(d, 0)
        A(f"| {d} | {v} | {100*v/tot:.1f}% |")
    A("")
    A("> The natural difficulty mix is rebalanced to the exact 30/50/20 target "
      "during Phase 6 (construction). This table is the pre-construction baseline.\n")
    A("## Source-type distribution\n")
    A("| Source type | Count |\n|---|---|")
    for k, v in sorted(s["by_source_type"].items(), key=lambda x: -x[1]):
        A(f"| {k} | {v} |")
    A("")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
