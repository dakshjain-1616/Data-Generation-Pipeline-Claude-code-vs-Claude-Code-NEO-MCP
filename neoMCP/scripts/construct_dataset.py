#!/usr/bin/env python3
"""
Phase 6: Dataset Construction (V3 — Data-Limited Stop)
Selects up to 100 records per category from the merged real-data pool.
Categories with fewer than 100 available records stay at their ceiling (data-limited stop).
No synthetic padding. No duplicates. Near-dedup enforced.
Difficulty targets 30/50/20 ±2% of the ACHIEVED total (not of 1000).
"""

import json
import os
import random
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256

import numpy as np

random.seed(42)
np.random.seed(42)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DATASET_DIR = os.path.join(BASE_DIR, "dataset")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
os.makedirs(DATASET_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)

MAX_PER_CATEGORY = 100
TARGET_DIFFICULTY = {"easy": 0.30, "medium": 0.50, "hard": 0.20}
DIFF_TOLERANCE = 0.02  # ±2%
NEAR_DUP_THRESHOLD = 0.85

CATEGORIES = [
    "api_integration", "tool_misuse", "context_mismanagement",
    "configuration_errors", "error_handling", "dependency_issues",
    "data_processing", "security_auth", "performance_hallucination",
    "workflow_orchestration",
]


def load_records(path):
    records = []
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def save_jsonl(records, path):
    with open(path, "w") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")


def parse_source_trace_string(st_str):
    """Parse a source_trace string like 'source_type::source_id::source_name' into a dict."""
    parts = st_str.split("::") if isinstance(st_str, str) else [str(st_str)]
    source_type = parts[0] if len(parts) >= 1 else "Unknown"
    source_id = parts[1] if len(parts) >= 2 else ""
    source_name = parts[2] if len(parts) >= 3 else source_type
    type_map = {
        "bug_reports": "Bug Reports",
        "github_issues": "GitHub Issues",
        "reddit_qa": "Reddit QA",
        "stackoverflow": "Stack Overflow",
    }
    display_type = type_map.get(source_type, source_type.replace("_", " ").title())
    return {
        "source_type": display_type,
        "source_id": source_id,
        "source_name": source_name,
        "url": "",
        "original_dataset": source_type,
        "is_synthetic": False,
    }


def ensure_source_trace_dict(record):
    """Ensure source_trace is a typed dict with all required fields."""
    st = record.get("source_trace")
    if isinstance(st, dict):
        for key in ["source_type", "source_id", "source_name", "url", "original_dataset", "is_synthetic"]:
            if key not in st:
                st[key] = ""
        st["is_synthetic"] = st.get("is_synthetic", False)
        return record
    record["source_trace"] = parse_source_trace_string(st if st else "")
    return record


def ensure_content_hash(record):
    """Compute content_hash from user_query. SHA-256 of user_query utf-8."""
    uq = record.get("user_query", "")
    record["content_hash"] = sha256(uq.encode("utf-8")).hexdigest()
    return record


def get_dedup_key(record):
    """Get dedup key: content_hash if present, else user_query text."""
    ch = record.get("content_hash")
    if ch and isinstance(ch, str) and len(ch) > 10:
        return ("hash", ch)
    uq = record.get("user_query", "")
    return ("query", uq.strip()[:500])


def filter_near_duplicates(records, threshold=NEAR_DUP_THRESHOLD):
    """
    Remove near-duplicate records (cosine >= threshold) from the pool.
    Keeps first occurrence, removes subsequent near-dupes.
    """
    try:
        from sentence_transformers import SentenceTransformer
        from sklearn.metrics.pairwise import cosine_similarity
    except ImportError:
        print("  ⚠️ sentence-transformers not available — skipping near-dup filter")
        return records

    queries = [r.get("user_query", "") for r in records]
    valid_indices = [i for i, q in enumerate(queries) if len(q.strip()) > 10]
    if len(valid_indices) < 2:
        return records

    valid_queries = [queries[i] for i in valid_indices]
    print(f"  Computing embeddings for {len(valid_queries)} queries (near-dup filter)...")
    try:
        model = SentenceTransformer("all-MiniLM-L6-v2")
        embeddings = model.encode(valid_queries, show_progress_bar=True)
    except Exception as e:
        print(f"  ⚠️ Embedding failed: {e}")
        return records

    if len(embeddings) < 2:
        return records

    sim_matrix = cosine_similarity(embeddings)

    keep = [True] * len(valid_indices)
    for i in range(len(sim_matrix)):
        if not keep[i]:
            continue
        for j in range(i + 1, len(sim_matrix)):
            if sim_matrix[i][j] >= threshold:
                keep[j] = False

    removed_indices = {valid_indices[i] for i, k in enumerate(keep) if not k}
    filtered = [r for i, r in enumerate(records) if i not in removed_indices]
    removed_count = len(records) - len(filtered)
    print(f"  Removed {removed_count} near-duplicate records (cosine >= {threshold})")
    return filtered


def get_near_dup_pairs(records, threshold=NEAR_DUP_THRESHOLD):
    """
    Find near-duplicate pairs among records.
    Returns dict mapping index -> list of (other_idx, score) for pairs >= threshold.
    """
    try:
        from sentence_transformers import SentenceTransformer
        from sklearn.metrics.pairwise import cosine_similarity
    except ImportError:
        return {}

    queries = [r.get("user_query", "") for r in records]
    valid_indices = [i for i, q in enumerate(queries) if len(q.strip()) > 10]
    if len(valid_indices) < 2:
        return {}

    valid_queries = [queries[i] for i in valid_indices]
    try:
        model = SentenceTransformer("all-MiniLM-L6-v2")
        embeddings = model.encode(valid_queries, show_progress_bar=False)
    except Exception:
        return {}

    if len(embeddings) < 2:
        return {}

    sim_matrix = cosine_similarity(embeddings)
    pairs = {}
    for i in range(len(sim_matrix)):
        for j in range(i + 1, len(sim_matrix)):
            if sim_matrix[i][j] >= threshold:
                orig_i = valid_indices[i]
                orig_j = valid_indices[j]
                pairs.setdefault(orig_i, []).append((orig_j, float(sim_matrix[i][j])))
                pairs.setdefault(orig_j, []).append((orig_i, float(sim_matrix[i][j])))
    return pairs


def main():
    print("=" * 60)
    print("Dataset Construction (V3 — Data-Limited Stop)")
    print("=" * 60)

    # ── 1. Load all records ──
    input_path = os.path.join(DATA_DIR, "classified_records.jsonl")
    expansion_path = os.path.join(DATA_DIR, "expansion_classified.jsonl")

    records = load_records(input_path)
    print(f"\nLoaded {len(records)} classified records")

    expansion_records = []
    if os.path.exists(expansion_path):
        expansion_records = load_records(expansion_path)
        print(f"Loaded {len(expansion_records)} expansion classified records")

    all_records = records + expansion_records
    print(f"Total raw records: {len(all_records)}")

    # ── 2. Ensure content_hash and source_trace for ALL records ──
    print("\n--- Normalizing schema ---")
    for i, r in enumerate(all_records):
        all_records[i] = ensure_content_hash(r)
        all_records[i] = ensure_source_trace_dict(r)

    # Verify no synthetic
    synth_count = sum(1 for r in all_records if r.get("source_trace", {}).get("is_synthetic"))
    print(f"  Synthetic records found: {synth_count}")

    # ── 3. Merge and dedup by content_hash OR user_query ──
    print("\n--- Deduplication (exact match by content_hash OR user_query) ---")
    seen_keys = {}
    merged = []
    for r in all_records:
        dk = get_dedup_key(r)
        if dk not in seen_keys:
            seen_keys[dk] = r
            merged.append(r)

    print(f"  After exact dedup: {len(merged)} records (removed {len(all_records) - len(merged)})")

    # ── 4. Near-dedup filter ──
    print("\n--- Near-Duplicate Filtering (cosine >= 0.85) ---")
    merged = filter_near_duplicates(merged)
    print(f"  After near-dedup: {len(merged)} records")

    # ── 5. Build category availability ──
    by_cat = defaultdict(list)
    for r in merged:
        cat = r.get("category", "unclassified")
        by_cat[cat].append(r)

    print("\n--- Category Availability ---")
    deficit_categories = {}
    for cat in CATEGORIES:
        available = len(by_cat.get(cat, []))
        cap = min(available, MAX_PER_CATEGORY)
        status = "✓" if available >= MAX_PER_CATEGORY else f"DATA-LIMITED ({available} available)"
        print(f"  {cat:35s} {available:5d} available → cap {cap:3d}  {status}")
        if available < MAX_PER_CATEGORY:
            deficit_categories[cat] = available

    # ── 6. Select up to 100 per category ──
    print("\n--- Selecting Records ---")
    selected = []
    used_keys = set()
    used_queries = set()

    for cat in CATEGORIES:
        pool = by_cat.get(cat, [])
        random.shuffle(pool)
        cat_cap = min(len(pool), MAX_PER_CATEGORY)
        cat_selected = []
        for r in pool:
            if len(cat_selected) >= cat_cap:
                break
            if get_dedup_key(r) not in used_keys and r.get("user_query", "") not in used_queries:
                cat_selected.append(r)
                used_keys.add(get_dedup_key(r))
                used_queries.add(r.get("user_query", ""))
        selected.extend(cat_selected)
        print(f"  {cat:35s} selected {len(cat_selected)}/{cat_cap} (available: {len(pool)})")

    total_selected = len(selected)
    print(f"\n  Total selected: {total_selected}")

    # ── 7. Check difficulty distribution — attempt rebalance if needed ──
    print("\n--- Difficulty Check ---")
    diff_dist = Counter(r.get("difficulty") for r in selected)
    achieved_total = total_selected

    def diff_within_tolerance():
        total = achieved_total
        if total == 0:
            return True
        cnts = Counter(r.get("difficulty") for r in selected)
        for level in ["easy", "medium", "hard"]:
            pct = cnts.get(level, 0) / total
            target = TARGET_DIFFICULTY[level]
            if not (target - DIFF_TOLERANCE <= pct <= target + DIFF_TOLERANCE):
                return False
        return True

    print(f"  Before rebalancing: easy={diff_dist.get('easy',0)} ({100*diff_dist.get('easy',0)/achieved_total:.1f}%), "
          f"medium={diff_dist.get('medium',0)} ({100*diff_dist.get('medium',0)/achieved_total:.1f}%), "
          f"hard={diff_dist.get('hard',0)} ({100*diff_dist.get('hard',0)/achieved_total:.1f}%)")

    if not diff_within_tolerance():
        print("  Attempting difficulty rebalance (swapping within same categories)...")
        selected_by_cat = defaultdict(list)
        for i, r in enumerate(selected):
            selected_by_cat[r.get("category", "unknown")].append((i, r))

        swaps = 0
        target_hard = int(TARGET_DIFFICULTY["hard"] * achieved_total)
        target_easy = int(TARGET_DIFFICULTY["easy"] * achieved_total)
        current_hard = diff_dist.get("hard", 0)
        current_easy = diff_dist.get("easy", 0)
        hard_deficit = target_hard - current_hard
        easy_surplus = current_easy - target_easy if current_easy > target_easy else 0

        if hard_deficit > 0 and easy_surplus > 0:
            available_hard_by_cat = defaultdict(list)
            for cat in CATEGORIES:
                for r in by_cat.get(cat, []):
                    if (r.get("difficulty") == "hard"
                            and get_dedup_key(r) not in used_keys
                            and r.get("user_query", "") not in used_queries):
                        available_hard_by_cat[cat].append(r)

            for cat in CATEGORIES:
                if swaps >= min(hard_deficit, easy_surplus):
                    break
                easy_indices = [idx for idx, r in selected_by_cat.get(cat, []) if r.get("difficulty") == "easy"]
                hard_pool = available_hard_by_cat.get(cat, [])
                for idx in easy_indices:
                    if swaps >= min(hard_deficit, easy_surplus) or not hard_pool:
                        break
                    candidate = hard_pool.pop(0)
                    candidate = ensure_content_hash(candidate)
                    candidate = ensure_source_trace_dict(candidate)
                    old_query = selected[idx].get("user_query", "")
                    selected[idx] = candidate
                    used_queries.discard(old_query)
                    used_queries.add(candidate.get("user_query", ""))
                    used_keys.discard(get_dedup_key(selected[idx]))
                    used_keys.add(get_dedup_key(candidate))
                    swaps += 1
            print(f"  Swapped {swaps} records")

        diff_dist = Counter(r.get("difficulty") for r in selected)
        print(f"  After rebalancing: easy={diff_dist.get('easy',0)} ({100*diff_dist.get('easy',0)/achieved_total:.1f}%), "
              f"medium={diff_dist.get('medium',0)} ({100*diff_dist.get('medium',0)/achieved_total:.1f}%), "
              f"hard={diff_dist.get('hard',0)} ({100*diff_dist.get('hard',0)/achieved_total:.1f}%)")

    # ── 8. Final near-dedup on FINAL selected set ──
    print("\n--- Final Near-Duplicate Check on Selected Set ---")
    near_dup_pairs = get_near_dup_pairs(selected, threshold=NEAR_DUP_THRESHOLD)
    if near_dup_pairs:
        print(f"  Found {len(near_dup_pairs)} records with near-duplicate pairs!")
        indices_to_remove = set()
        for i in sorted(near_dup_pairs.keys()):
            if i in indices_to_remove:
                continue
            for j, score in near_dup_pairs[i]:
                if j > i:
                    indices_to_remove.add(j)
        print(f"  Removing {len(indices_to_remove)} near-duplicate records")
        selected = [r for i, r in enumerate(selected) if i not in indices_to_remove]
        print(f"  After final near-dedup: {len(selected)} records")
    else:
        print("  No near-duplicate pairs found in selected set")

    total_selected = len(selected)

    # ── 9. Assign sequential globally-unique IDs ──
    print("\n--- Assigning IDs ---")
    for i, r in enumerate(selected):
        selected[i]["id"] = f"AGENT-FAIL-{i+1:04d}"

    # ── 10. Enrich records (ensure all required fields) ──
    print("\n--- Enriching records ---")
    for i, r in enumerate(selected):
        if not r.get("expected_tools"):
            r["expected_tools"] = ["python"]
        if not r.get("evaluation_criteria"):
            r["evaluation_criteria"] = []
        if not r.get("success_conditions"):
            r["success_conditions"] = []
        r["content_hash"] = sha256(r.get("user_query", "").encode("utf-8")).hexdigest()
        selected[i] = r

    # ── 11. Final Validation ──
    print("\n--- Final Validation ---")

    ids = [r["id"] for r in selected]
    id_dupes = {i for i in ids if ids.count(i) > 1}
    if id_dupes:
        print(f"  ❌ DUPLICATE IDs: {id_dupes}")
    else:
        print(f"  ✓ Duplicate IDs: NONE")

    queries = [r.get("user_query", "") for r in selected]
    dup_queries = {q for q in queries if queries.count(q) > 1}
    if dup_queries:
        print(f"  ❌ DUPLICATE QUERIES: {len(dup_queries)}")
    else:
        print(f"  ✓ Duplicate queries: NONE")

    missing_hash = sum(1 for r in selected if not r.get("content_hash"))
    print(f"  ✓ Content hash: ALL PRESENT" if not missing_hash else f"  ❌ MISSING content_hash: {missing_hash}")

    schema_errors = 0
    required_fields = ["id", "category", "difficulty", "user_query", "root_cause",
                       "expected_tools", "evaluation_criteria", "success_conditions",
                       "metadata", "source_trace"]
    list_fields = ["expected_tools", "evaluation_criteria", "success_conditions"]
    st_required = ["source_type", "source_id", "source_name", "url", "original_dataset", "is_synthetic"]

    for r in selected:
        for field in required_fields:
            if field not in r:
                schema_errors += 1
                print(f"  ❌ MISSING field {field} in {r.get('id', '?')}")
        for lf in list_fields:
            if not isinstance(r.get(lf), list):
                schema_errors += 1
                print(f"  ❌ TYPE ERROR {lf}: {type(r.get(lf)).__name__}")
        if not isinstance(r.get("source_trace"), dict):
            schema_errors += 1
            print(f"  ❌ TYPE ERROR source_trace: {type(r.get('source_trace')).__name__}")

    for r in selected:
        st = r.get("source_trace", {})
        for key in st_required:
            if key not in st:
                schema_errors += 1
                print(f"  ❌ MISSING source_trace.{key} in {r.get('id', '?')}")

    null_provenance = sum(1 for r in selected
                          if not r.get("source_trace", {}).get("source_id"))
    print(f"  ✓ Null provenance: NONE" if not null_provenance else f"  ❌ NULL provenance: {null_provenance}")

    synth = sum(1 for r in selected
                if r.get("source_trace", {}).get("is_synthetic"))
    print(f"  ✓ Synthetic records: NONE" if not synth else f"  ❌ SYNTHETIC records: {synth}")
    print(f"  Total schema errors: {schema_errors}")

    # ── 12. Difficulty tolerance check ──
    print("\n--- Difficulty Distribution (target: 30/50/20 ±2% of achieved total) ---")
    diff_dist = Counter(r.get("difficulty") for r in selected)
    total = len(selected)
    for d in ["easy", "medium", "hard"]:
        cnt = diff_dist.get(d, 0)
        pct = 100 * cnt / total if total > 0 else 0
        tgt = TARGET_DIFFICULTY[d] * 100
        lo = tgt - DIFF_TOLERANCE * 100
        hi = tgt + DIFF_TOLERANCE * 100
        ok = lo <= pct <= hi
        print(f"  {d:10s} {cnt:4d} ({pct:.1f}%) target={tgt:.0f}% ±{DIFF_TOLERANCE*100:.0f}%  {'✓' if ok else '⚠️'}")

    # ── 13. Save ──
    output_path = os.path.join(DATASET_DIR, "benchmark_dataset.jsonl")
    save_jsonl(selected, output_path)
    print(f"\n✅ Dataset saved → {output_path}")
    print(f"   Records: {len(selected)}")

    # ── 14. Print final summary ──
    cat_dist = Counter(r["category"] for r in selected)
    print("\n📊 Final Per-Category Counts:")
    for cat in CATEGORIES:
        cnt = cat_dist.get(cat, 0)
        marker = "✓" if cnt >= MAX_PER_CATEGORY else f"⚠️ DATA-LIMITED ({cnt} records)"
        print(f"  {cat:35s} {cnt:4d}  {marker}")
    print(f"\n  TOTAL: {len(selected)}")

    print("\n📊 Final Difficulty Distribution:")
    for d in ["easy", "medium", "hard"]:
        cnt = diff_dist.get(d, 0)
        print(f"  {d:10s} {cnt:4d} ({100*cnt/len(selected):.1f}%)")

    # ── 15. Write construction summary ──
    summary = {
        "timestamp": datetime.now().isoformat(),
        "total_records": len(selected),
        "max_per_category": MAX_PER_CATEGORY,
        "near_dedup_threshold": NEAR_DUP_THRESHOLD,
        "category_counts": {cat: cat_dist.get(cat, 0) for cat in CATEGORIES},
        "difficulty_counts": {d: diff_dist.get(d, 0) for d in ["easy", "medium", "hard"]},
        "deficit_categories": {cat: cnt for cat, cnt in deficit_categories.items()},
        "data_limited_stop": True,
    }
    summary_path = os.path.join(DATA_DIR, "dataset_construction_summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\n📄 Summary → {summary_path}")


if __name__ == "__main__":
    main()