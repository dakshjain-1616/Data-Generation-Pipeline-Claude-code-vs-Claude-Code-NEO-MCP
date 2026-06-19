#!/usr/bin/env python3
"""
Phase 2: Data Collection (REWRITTEN - V2)
Loads 4 HuggingFace datasets, samples records, converts to target schema.
Adds: typed source_trace as dict, relevance gate, content hash before mutations.
Increases max_records from 300 to 1000 per source.
"""

import hashlib
import json
import os
import random
import re
import sys
from collections import Counter
from datetime import datetime

import numpy as np
from datasets import load_dataset

# Fixed seeds for reproducibility
random.seed(42)
np.random.seed(42)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)


# ── Off-topic subreddits to filter out ──────────────────────────────────────
OFF_TOPIC_SUBREDDITS = {
    "AskOldPeople", "AskDocs", "AskAnAmerican", "NoStupidQuestions", "ask",
    "AskReddit", "AskHistorians", "AskScience", "explainlikeimfive",
    "relationships", "relationship_advice", "dating_advice", "personalfinance",
    "legaladvice", "cooking", "food", "travel", "pics", "funny", "gaming",
    "movies", "television", "music", "art", "books", "aww", "mildlyinteresting",
    "todayilearned", "showerthoughts", "lifehacks", "DIY", "crafts",
}

# Labels that indicate content needs translation / non-English
TRANSLATION_REQUIRED_LABELS = {"*english-please", "translation-required-spanish",
    "translation-required-portuguese-brazil", "translation-required-japanese",
    "translation-required-german", "translation-required-french",
    "translation-required-chinese", "translation-required-russian",
    "translation-required-italian", "translation-required-korean",
    "translation-required-dutch", "translation-required", "translation-required-"}

# ── Source configurations ──────────────────────────────────────────────────────

SOURCES = {
    "github_issues": {
        "dataset_id": "sharjeelyunus/github-issues-dataset",
        "split": "train",
        "source_type": "GitHub Issues",
        "source_name": "github_issues",
        "max_records": 1000,
        "fields": {"id": "id", "title": "title", "body": "body", "repo": "repo", "labels": "labels"},
    },
    "stackoverflow": {
        "dataset_id": "pacovaldez/stackoverflow-questions",
        "split": "train",
        "source_type": "Stack Overflow",
        "source_name": "stackoverflow",
        "max_records": 1000,
        "fields": {"title": "title", "body": "body", "label": "label"},
    },
    "reddit_qa": {
        "dataset_id": "pinecone/reddit-qa",
        "split": "train",
        "source_type": "Reddit QA",
        "source_name": "reddit_qa",
        "max_records": 1000,
        "fields": {"question": "question", "comment": "comment", "sub": "sub", "thread_id": "thread_id"},
    },
    "bug_reports": {
        "dataset_id": "av9ash/multilingual_bug_reports_with_translations",
        "split": "train",
        "source_type": "Bug Reports",
        "source_name": "bug_reports",
        "max_records": 1000,
        "fields": {"title": "title", "body": "body", "translation": "translation", "labels": "labels", "created_at": "created_at"},
    },
}


def clean_html(raw_text):
    """Simple HTML tag removal."""
    if not raw_text:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw_text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def compute_content_hash(text):
    """Compute SHA-256 hash of content BEFORE any truncation/mutation."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def is_off_topic_reddit(subreddit):
    """Check if a subreddit is off-topic (non-technical/non-AI-failure related)."""
    if not subreddit:
        return False
    # Normalize: remove r/ prefix
    sub = subreddit.strip().lower().replace("r/", "")
    # Check against known off-topic subreddits
    for bad in OFF_TOPIC_SUBREDDITS:
        if sub == bad.lower() or sub.startswith(bad.lower()):
            return True
    return False


def has_translation_label(labels_str):
    """Check if labels indicate content requires translation (non-English)."""
    if not labels_str:
        return False
    labels_lower = labels_str.lower()
    for tl in TRANSLATION_REQUIRED_LABELS:
        if tl.lower() in labels_lower:
            return True
    return False


def make_source_trace(source_name, source_type, source_id, source_row):
    """Build a typed source_trace dict."""
    url = ""
    original_dataset = source_name
    is_synthetic = False

    if source_name == "github_issues":
        url = f"https://github.com/{source_row.get('repo', 'unknown')}/issues/{source_row.get('id', '')}"
        source_id = str(source_row.get('id', ''))
    elif source_name == "stackoverflow":
        url = f"https://stackoverflow.com/questions/{source_id}"
    elif source_name == "reddit_qa":
        sub = source_row.get('sub', 'unknown')
        thread_id = source_row.get('thread_id', '')
        url = f"https://reddit.com/r/{sub}/comments/{thread_id}"
        source_id = thread_id
    elif source_name == "bug_reports":
        source_id = str(source_row.get('number', source_id))
        url = f"https://github.com/issues/{source_id}"

    return {
        "source_type": source_type,
        "source_id": source_id,
        "source_name": source_name,
        "url": url,
        "original_dataset": original_dataset,
        "is_synthetic": is_synthetic,
    }


def make_record(source_name, source_type, source_row, idx):
    """Convert a raw dataset row to the unified schema with typed source_trace."""
    # Build raw content first
    if source_name == "github_issues":
        raw_content = clean_html(f"{source_row.get('title', '')} — {source_row.get('body', '')}")
    elif source_name == "stackoverflow":
        body = clean_html(source_row.get("body", ""))
        raw_content = clean_html(f"{source_row.get('title', '')} — {body}")
    elif source_name == "reddit_qa":
        raw_content = clean_html(f"{source_row.get('question', '')} — {source_row.get('comment', '')}")
    elif source_name == "bug_reports":
        body = source_row.get("translation", "") or source_row.get("body", "")
        raw_content = clean_html(f"{source_row.get('title', '')} — {body}")
    else:
        raw_content = ""

    # Capture content hash BEFORE truncation
    content_hash = compute_content_hash(raw_content)

    # Build source_trace dict
    source_trace = make_source_trace(source_name, source_type, idx, source_row)

    # Truncate long queries
    user_query = raw_content
    if len(user_query) > 2000:
        user_query = user_query[:2000] + "..."

    record = {
        "id": f"AGENT-FAIL-{source_name[:3].upper()}-{idx:04d}",
        "category": "unclassified",
        "difficulty": "medium",
        "user_query": user_query,
        "root_cause": "",
        "expected_tools": [],
        "evaluation_criteria": [],
        "success_conditions": [],
        "content_hash": content_hash,
        "metadata": {
            "source_type": source_type,
            "source_name": source_name,
            "collection_date": datetime.now().isoformat(),
            "version": "2.0",
        },
        "source_trace": source_trace,
    }

    return record


def pass_relevance_gate(source_name, source_row):
    """Check if a record passes the relevance gate. Return (pass, reason)."""
    if source_name == "reddit_qa":
        sub = source_row.get("sub", "")
        if is_off_topic_reddit(sub):
            return False, f"off_topic_subreddit:{sub}"
        # Check if question/comment contains any technical content
        question = source_row.get("question", "") or ""
        comment = source_row.get("comment", "") or ""
        combined = question + " " + comment
        technical_keywords = [
            "error", "bug", "fail", "crash", "exception", "code", "script",
            "python", "java", "javascript", "api", "server", "database",
            "deploy", "build", "compile", "install", "config", "docker",
            "kubernetes", "linux", "windows", "mac", "terminal", "command",
            "function", "class", "method", "library", "package", "dependency",
            "version", "update", "upgrade", "migration", "permission",
            "access", "login", "auth", "token", "ssl", "https", "http",
            "404", "500", "timeout", "connection", "network", "port",
            "memory", "disk", "cpu", "performance", "slow", "hang",
            "format", "parse", "json", "xml", "csv", "encoding",
            "compile", "runtime", "syntax", "typeerror", "valueerror",
            "keyerror", "importerror", "modulenotfound", "attributeerror",
            "indexerror", "assertionerror", "stopiteration",
            "programming", "software", "developer", "engineering",
        ]
        if not any(kw in combined.lower() for kw in technical_keywords):
            return False, f"non_technical_content"

    if source_name == "bug_reports":
        labels = source_row.get("labels", "") or ""
        if has_translation_label(labels):
            return False, f"translation_required"
        # Skip non-English titles/bodies even without translation labels
        title = source_row.get("title", "") or ""
        body = source_row.get("body", "") or ""
        combined = title + " " + body
        # Check for non-ASCII characters as a heuristic (many non-English reports)
        # But only if translation is empty or None
        translation = source_row.get("translation", "") or ""
        if not translation:
            non_ascii_ratio = sum(1 for c in combined if ord(c) > 127) / max(len(combined), 1)
            if non_ascii_ratio > 0.3:
                return False, f"non_english_no_translation"

    return True, ""


def collect_source(source_name, config):
    """Collect and sample records from a single HuggingFace dataset with relevance gate."""
    dataset_id = config["dataset_id"]
    split = config["split"]
    max_records = config["max_records"]
    source_type = config["source_type"]

    print(f"  Loading {dataset_id} (split={split})...")
    ds = load_dataset(dataset_id, split=split, streaming=True)

    records = []
    skipped_count = 0
    skip_reasons = Counter()

    for i, row in enumerate(ds):
        if len(records) >= max_records:
            break

        # Relevance gate
        passes, reason = pass_relevance_gate(source_name, row)
        if not passes:
            skipped_count += 1
            skip_reasons[reason] += 1
            if skipped_count <= 3:
                print(f"    ⏭ Skipped [{reason}] row {i}")
            continue

        record = make_record(source_name, source_type, row, i)
        records.append(record)
        if (i + 1) % 200 == 0:
            print(f"    ... collected {len(records)} from {source_name} (skipped {skipped_count})")

    print(f"  Collected {len(records)} records from {source_name} (skipped {skipped_count})")
    if skip_reasons:
        for reason, count in skip_reasons.most_common():
            print(f"    Skip reasons: {reason}: {count}")
    return records, skip_reasons


def main():
    print("=" * 60)
    print("Phase 2: Data Collection (V2)")
    print("=" * 60)

    all_records = []
    source_stats = {}
    total_skipped = Counter()

    for source_name, config in SOURCES.items():
        print(f"\n--- Collecting from {source_name} ({config['dataset_id']}) ---")
        try:
            records, skip_reasons = collect_source(source_name, config)
            all_records.extend(records)
            total_skipped += skip_reasons
            source_stats[source_name] = {
                "dataset_id": config["dataset_id"],
                "source_type": config["source_type"],
                "records_collected": len(records),
                "records_skipped": sum(skip_reasons.values()),
                "skip_reasons": dict(skip_reasons.most_common(10)),
                "sample_ids": [r["id"] for r in records[:5]],
            }
        except Exception as e:
            print(f"  ERROR collecting {source_name}: {e}")
            import traceback
            traceback.print_exc()
            source_stats[source_name] = {
                "dataset_id": config["dataset_id"],
                "source_type": config["source_type"],
                "records_collected": 0,
                "error": str(e),
            }

    # ── Summary ──
    total = len(all_records)
    print(f"\n{'='*60}")
    print(f"Total records collected: {total}")

    by_type = {}
    for r in all_records:
        st = r["metadata"]["source_type"]
        by_type[st] = by_type.get(st, 0) + 1

    print(f"Records by source type: {json.dumps(by_type, indent=2)}")

    # Count typed source_trace
    typed_traces = sum(1 for r in all_records if isinstance(r.get("source_trace"), dict))
    print(f"Typed source_trace (dict): {typed_traces}/{total}")

    # Count content_hash presence
    has_hashes = sum(1 for r in all_records if r.get("content_hash"))
    print(f"Content hash present: {has_hashes}/{total}")

    # ── Save raw data summary ──
    raw_data_path = os.path.join(DATA_DIR, "raw_data_summary.json")
    summary = {
        "pipeline_phase": "data_collection_v2",
        "timestamp": datetime.now().isoformat(),
        "total_records": total,
        "typed_source_trace": typed_traces,
        "has_content_hash": has_hashes,
        "source_stats": source_stats,
        "records_by_type": by_type,
        "reproducibility": {
            "random_seed": 42,
            "numpy_seed": 42,
        },
    }
    with open(raw_data_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nSaved raw data summary to {raw_data_path}")

    # Save all records as JSONL
    all_records_path = os.path.join(DATA_DIR, "raw_records.jsonl")
    with open(all_records_path, "w") as f:
        for r in all_records:
            f.write(json.dumps(r) + "\n")
    print(f"Saved {total} records to {all_records_path}")

    # ── Generate Collection Report ──
    report_lines = [
        "# Data Collection Report (V2)",
        "",
        f"**Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## Summary",
        "",
        f"- **Total Records Collected**: {total}",
        f"- **Number of Sources**: {len(source_stats)}",
        f"- **Typed source_trace (dict)**: {typed_traces}/{total}",
        f"- **Content hash captured**: {has_hashes}/{total}",
        "",
        "## Per-Source Breakdown",
        "",
        "| Source | Dataset ID | Source Type | Records Collected | Records Skipped |",
        "|--------|-----------|-------------|------------------|-----------------|",
    ]
    for sname, sstat in source_stats.items():
        report_lines.append(
            f"| {sname} | {sstat['dataset_id']} | {sstat['source_type']} | {sstat['records_collected']} | {sstat.get('records_skipped', 0)} |"
        )

    report_lines.extend([
        "",
        "## Skip Reasons",
        "",
    ])
    if total_skipped:
        report_lines.append("| Reason | Count |")
        report_lines.append("|--------|-------|")
        for reason, count in total_skipped.most_common():
            report_lines.append(f"| {reason} | {count} |")

    report_lines.extend([
        "",
        "## Records by Source Type",
        "",
    ])
    for stype, count in sorted(by_type.items()):
        report_lines.append(f"- **{stype}**: {count} records ({100*count/total:.1f}%)")

    report_lines.extend([
        "",
        "## Methodology (V2 Changes)",
        "",
        "- **max_records per source**: 300 → 1000 (increased collection)",
        "- **Relevance gate**: Off-topic subreddits (AskOldPeople, AskDocs, etc.) filtered out",
        "- **Translation gate**: Records with translation-required labels or non-English without translation are dropped",
        "- **source_trace**: Now a typed dict with {source_type, source_id, source_name, url, original_dataset, is_synthetic}",
        "- **Content hash**: SHA-256 of raw user_query captured BEFORE truncation",
        "",
        "## Schema Fields",
        "",
        "| Field | Type | Description |",
        "|-------|------|-------------|",
        '| id | string | Unique identifier: AGENT-FAIL-{SRC}-{NNNN} |',
        "| category | string | To be classified (default: unclassified) |",
        "| difficulty | string | To be classified (default: medium) |",
        "| user_query | string | The user's request or problem description |",
        "| root_cause | string | To be filled in later phases |",
        "| expected_tools | list | To be filled in later phases |",
        "| evaluation_criteria | list | To be filled in later phases |",
        "| success_conditions | list | To be filled in later phases |",
        "| content_hash | string | SHA-256 of user_query before truncation |",
        "| metadata | object | Source type, collection date, version |",
        "| source_trace | dict | Typed provenance: source_type, source_id, source_name, url, original_dataset, is_synthetic |",
    ])

    report_path = os.path.join(REPORTS_DIR, "collection_report.md")
    with open(report_path, "w") as f:
        f.write("\n".join(report_lines))
    print(f"Saved collection report to {report_path}")

    print("\n✅ Phase 2 complete!")
    return total


if __name__ == "__main__":
    total = main()
    print(f"\nSuccessfully collected {total} records across {len(SOURCES)} sources.")