#!/usr/bin/env python3
"""
extract.py — Live extraction stage: raw scraped issues -> structured records.

Turns the frozen `data/raw/live_snapshot.json` (built by `collect_data.py
--live-full`) into benchmark-schema records that flow into the SAME downstream
pipeline (clean -> dedup -> classify -> audit -> remediate -> verify), unchanged.

Provider: **OpenRouter** (OpenAI-compatible) via llm_client.py.
  * If OPENROUTER_API_KEY is set  -> LLM extraction (high quality).
  * If not (default)              -> deterministic heuristic extraction.
Either way the output schema is identical, so the rest of the pipeline is
provider-agnostic. The only credential a real run REQUIRES is a GitHub token
(for collection); the LLM key is optional.

Output:
  data/raw/raw_records.jsonl         (real-data records, pipeline-compatible)
  data/raw_data_summary.json
  reports/collection_report.md       (refreshed for the live build)
"""
import argparse
import os
import re
import sys

import common as C
import llm_client
from classify import SIGNATURES  # reuse the keyword classifier signatures

ECFG = C.CONFIG["extraction"]

SYSTEM = (
    "You label AI-agent failure reports for a benchmark. Read the issue and return "
    "a STRICT JSON object with keys: category (one of: " + ", ".join(C.CATEGORY_LIST) +
    "), difficulty (easy|medium|hard), user_query (rephrase the issue as a concise "
    "first-person user request, <=240 chars), root_cause (one sentence on the "
    "underlying agent failure), expected_tools (array of 2-4 snake_case tool names), "
    "confidence (0-1 float for how clearly this is an agent failure of that "
    "category). Use only the provided text; do not invent specifics."
)


def _clean(s):
    return " ".join((s or "").split()).strip()


def heuristic_category(text):
    text = text.lower()
    scores = {c: sum(1 for kw in kws if kw in text) for c, kws in SIGNATURES.items()}
    best = max(scores, key=lambda c: scores[c])
    total = sum(scores.values())
    conf = (scores[best] / total) if total else 0.0
    return best, round(conf, 3), total


HARD_MARKERS = ["race", "deadlock", "concurrent", "concurrency", "production",
                "security", "secret leak", "data loss", "corruption", "intermittent",
                "infinite loop", "multiple agents", "under load", "scal", "distributed",
                "rollback", "non-deterministic", "flaky", "heisenbug"]
EASY_MARKERS = ["how do i", "how to", "is it possible", "can i ", "cannot find",
                "not working", "doesn't work", "importerror", "modulenotfound",
                "typeerror", "missing argument", "404", "401", "simple", "beginner",
                "getting started", "what is the", "where do i"]


def real_difficulty(title, body):
    text = (title + " " + body).lower()
    hard = sum(1 for m in HARD_MARKERS if m in text)
    easy = sum(1 for m in EASY_MARKERS if m in text)
    if len(title) < 60 and any(text.startswith(p) for p in ("how ", "can ", "what ", "where ", "is it")):
        easy += 1
    if hard >= 1 and hard >= easy:
        return "hard"
    if easy >= 1 and easy > hard:
        return "easy"
    return "medium"


def heuristic_extract(item):
    title = _clean(item.get("title"))
    body = _clean(item.get("body"))
    text = f"{title}. {body}"
    hint = item.get("category_hint")
    cat, conf, total = heuristic_category(text)
    # prefer the query-derived hint when the classifier is weak/ambiguous
    if hint and (total == 0 or conf < 0.34):
        cat, conf = hint, max(conf, 0.4)
    diff = real_difficulty(title, body)
    pool = C.CATEGORIES[cat]["tool_pool"]
    found = [t for t in pool if t in text]
    tools = list(dict.fromkeys(found + pool))[:3] if not found else \
        list(dict.fromkeys(found + pool))[:3]
    uq = title if len(title) >= 25 else (title + ". " + body)[:240]
    rc = (body[:200] if len(body) >= 25
          else f"Reported agent failure of type {cat}: {title}.")
    return {"category": cat, "difficulty": diff, "user_query": uq[:300],
            "root_cause": rc, "expected_tools": tools,
            "confidence": conf, "method": "heuristic"}


def llm_extract(item):
    user = (f"SOURCE: {item.get('source_type')} repo={item.get('repo')}\n"
            f"TITLE: {item.get('title')}\nBODY:\n{item.get('body')}\n\n"
            "Return the JSON object now.")
    obj, meta = llm_client.chat_json(SYSTEM, user)
    obj.setdefault("confidence", 0.7)
    obj["method"] = f"openrouter:{meta['model']}"
    # normalize/guard EVERY schema field so a partial LLM reply never crashes
    # the downstream build step.
    if obj.get("category") not in C.CATEGORY_LIST:
        obj["category"] = item.get("category_hint") or heuristic_category(
            f"{item.get('title')} {item.get('body')}")[0]
    if obj.get("difficulty") not in C.DIFFICULTIES:
        obj["difficulty"] = real_difficulty(_clean(item.get("title")),
                                            _clean(item.get("body")))
    tools = obj.get("expected_tools") or []
    if not isinstance(tools, list) or not tools:
        obj["expected_tools"] = C.CATEGORIES[obj["category"]]["tool_pool"][:3]
    if not isinstance(obj.get("user_query"), str) or len(obj.get("user_query", "").strip()) < 12:
        obj["user_query"] = _clean(item.get("title")) or _clean(item.get("body"))[:200]
    if not isinstance(obj.get("root_cause"), str) or len(obj.get("root_cause", "").strip()) < 12:
        obj["root_cause"] = _clean(item.get("body"))[:200] or \
            f"Agent failure of type {obj['category']} reported in {item.get('repo')}."
    return obj


def to_record(item, ext, seq):
    cat = ext["category"]
    meta = C.CATEGORIES[cat]
    tool0 = ext["expected_tools"][0] if ext["expected_tools"] else meta["tool_pool"][0]
    tech = _guess_tech(item)
    rec = {
        "id": f"neo-LIVE-{meta['code']}-{seq:05d}",
        "category": cat,
        "difficulty": ext["difficulty"],
        "user_query": _clean(ext["user_query"]),
        "root_cause": _clean(ext["root_cause"]),
        "expected_tools": [t.strip() for t in ext["expected_tools"] if t.strip()][:4],
        "evaluation_criteria": C._criteria(__import__("random").Random(seq), cat, tool0),
        "success_conditions": C._success(__import__("random").Random(seq + 1), cat, tool0,
                                         item.get("repo") or "the target resource"),
        "metadata": {
            "technology": tech,
            "resource": item.get("repo") or "n/a",
            "error_signal": _guess_error(item),
            "tags": sorted(set([cat, meta["code"].lower()] + (item.get("labels") or []))),
            "base_difficulty_hint": ext["difficulty"],
            "behavioral_attributes": C._behavior(cat),
            "extraction": {"method": ext["method"], "confidence": ext["confidence"]},
        },
        "source_trace": {
            "source_type": item.get("source_type"),
            "source_ref": item.get("url"),
            "url_pattern": item.get("url"),          # REAL permalink
            "collection_method": "live_scrape_extract",
            "query_used": item.get("category_hint") or "secondary_source",
            "retrieved_at": C.RUN_DATE,
            "transformation_history": [],
        },
    }
    C.add_trace(rec, "collect", "live_scraped", item.get("source_type"))
    C.add_trace(rec, "extract", "extracted", ext["method"])
    return rec


_TECHS = ["langchain", "langgraph", "llamaindex", "openai", "anthropic", "autogen",
          "crewai", "mcp", "claude", "cursor", "aider", "semantic-kernel", "dspy"]


def _guess_tech(item):
    text = f"{item.get('title','')} {item.get('repo','')} {item.get('body','')}".lower()
    for t in _TECHS:
        if t in text:
            return t
    return item.get("repo", "unknown").split("/")[-1] if item.get("repo") else "unknown"


def _guess_error(item):
    text = f"{item.get('title','')} {item.get('body','')}".lower()
    for code in ["401", "403", "429", "500", "timeout", "enoent", "jsondecode",
                 "schema", "context length", "404"]:
        if code in text:
            return code
    return "n/a"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", default=None)
    ap.add_argument("--limit", type=int, default=0, help="cap items (smoke test)")
    args = ap.parse_args()
    cfg = C.CONFIG
    if args.limit:
        cfg["extraction"]["max_items"] = args.limit

    snap_path = args.snapshot or ECFG["snapshot_path"]
    full = C.p(snap_path)
    if not os.path.exists(full):
        full = C.p(ECFG["fallback_snapshot_path"])
        print(f"[extract] snapshot '{snap_path}' not found; "
              f"using fallback {ECFG['fallback_snapshot_path']}")
    snap = C.read_json(full)
    items = snap.get("items") or snap.get("records") or []

    use_llm = llm_client.available()
    print(f"[extract] items={len(items)} provider="
          f"{'openrouter:'+ECFG['model'] if use_llm else 'heuristic (no OPENROUTER_API_KEY)'}")

    if cfg["extraction"].get("max_items"):
        items = items[:cfg["extraction"]["max_items"]]

    llm_failures = {"n": 0}

    def _extract_one(it):
        if use_llm:
            try:
                return llm_extract(it)
            except Exception:  # noqa: BLE001 - bad key / rate limit / parse -> degrade
                llm_failures["n"] += 1
                return heuristic_extract(it)
        return heuristic_extract(it)

    # concurrent LLM extraction (heuristic path is fast enough sequentially)
    exts = [None] * len(items)
    if use_llm:
        from concurrent.futures import ThreadPoolExecutor
        workers = cfg["extraction"].get("max_workers", 8)
        done = {"n": 0}
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futs = {pool.submit(_extract_one, it): i for i, it in enumerate(items)}
            for fut in futs:
                pass
            from concurrent.futures import as_completed
            for fut in as_completed(futs):
                exts[futs[fut]] = fut.result()
                done["n"] += 1
                if done["n"] % 250 == 0:
                    print(f"[extract] {done['n']}/{len(items)} extracted "
                          f"(llm_failures={llm_failures['n']})")
    else:
        exts = [_extract_one(it) for it in items]

    records, dropped, build_errors = [], 0, 0
    seq = 1
    for it, ext in zip(items, exts):
        if not ext or ext.get("confidence", 0) < cfg["extraction"]["confidence_threshold"]:
            dropped += 1
            continue
        try:
            records.append(to_record(it, ext, seq))
            seq += 1
        except Exception as e:  # noqa: BLE001 - never let one item lose the run
            build_errors += 1
            if build_errors <= 3:
                print(f"[extract] skipped 1 item (build error: {type(e).__name__})")
    if build_errors:
        print(f"[extract] skipped {build_errors} items with build errors")
    if llm_failures["n"]:
        print(f"[extract] note: {llm_failures['n']} items fell back to heuristic "
              f"after LLM errors")

    C.write_jsonl(C.p("data", "raw", "raw_records.jsonl"), records)
    by_cat, by_src = {}, {}
    for r in records:
        by_cat[r["category"]] = by_cat.get(r["category"], 0) + 1
        by_src[r["source_trace"]["source_type"]] = \
            by_src.get(r["source_trace"]["source_type"], 0) + 1
    summary = {
        "pipeline_stage": "collection_live_extract",
        "run_date": C.RUN_DATE,
        "total_raw_records": len(records),
        "snapshot_items": len(items),
        "dropped_low_confidence": dropped,
        "extraction_provider": ("openrouter:" + ECFG["model"]) if use_llm else "heuristic",
        "by_category": by_cat,
        "by_source_type": by_src,
        "note": "Records derived from REAL scraped issues; user_query/root_cause are "
                "extracted from source text. Real-data builds are reproducible against "
                "the frozen snapshot, not a seed.",
    }
    C.write_json(C.p("data", "raw_data_summary.json"), summary)
    print(f"[extract] records={len(records)} dropped={dropped} "
          f"by_category={by_cat}")
    print("[extract] -> data/raw/raw_records.jsonl  (run clean_data.py next)")


if __name__ == "__main__":
    sys.exit(main())
