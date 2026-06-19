#!/usr/bin/env python3
"""
Phase 3: Data Cleaning
Removes spam/low-info/corrupted records, normalizes text.
Produces data/cleaned_data_summary.json and reports/cleaning_report.md
"""

import json
import os
import random
import unicodedata
from collections import Counter
from datetime import datetime

import numpy as np

random.seed(42)
np.random.seed(42)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)


def load_records(path):
    """Load records from JSONL file."""
    records = []
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def normalize_text(text):
    """Normalize text: strip whitespace, unify line endings, NFC Unicode, collapse spaces."""
    if not text:
        return ""
    # Normalize Unicode to NFC
    text = unicodedata.normalize("NFC", text)
    # Replace various line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Strip leading/trailing whitespace
    text = text.strip()
    # Collapse multiple spaces
    import re
    text = re.sub(r" {2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def is_low_quality(text, min_chars=10):
    """Check if text is low quality (too short, mostly noise)."""
    if not text or len(text) < min_chars:
        return True
    # Check for mostly punctuation/symbols
    alpha_ratio = sum(c.isalpha() for c in text) / max(len(text), 1)
    if alpha_ratio < 0.2:
        return True
    # Check for placeholder text
    placeholders = ["todo", "fixme", "lorem ipsum", "sample text", "test test"]
    if any(p in text.lower() for p in placeholders) and len(text) < 50:
        return True
    return False


def is_spam(text):
    """Detect spam: excessive caps, repetitive characters, promotional content."""
    if not text:
        return False
    # Excessive caps ratio
    caps_ratio = sum(1 for c in text if c.isupper()) / max(len([c for c in text if c.isalpha()]), 1)
    if caps_ratio > 0.7 and len(text) > 20:
        return True
    # Repetitive characters (e.g., "aaaaaa", "!!!!!!")
    import re
    if re.search(r"(.)\1{5,}", text):
        return True
    # Common spam patterns
    spam_patterns = [
        "buy now", "click here", "subscribe", "free money", "earn cash",
        "http://", "https://", "www.",  # URLs in query text are suspicious
    ]
    if len(text) < 100:
        for pattern in spam_patterns:
            if pattern in text.lower():
                return True
    return False


def is_corrupted(record):
    """Check if a record has corrupted data."""
    # Missing required fields
    for field in ["id", "user_query", "metadata"]:
        if field not in record:
            return True
    # user_query must be a string
    if not isinstance(record.get("user_query"), str):
        return True
    # Metadata must have source_type
    meta = record.get("metadata", {})
    if not isinstance(meta, dict) or "source_type" not in meta:
        return True
    # Check for encoding errors
    try:
        record["user_query"].encode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return True
    return False


def main():
    print("=" * 60)
    print("Phase 3: Data Cleaning")
    print("=" * 60)

    # ── Load records ──
    raw_path = os.path.join(DATA_DIR, "raw_records.jsonl")
    if not os.path.exists(raw_path):
        print(f"ERROR: {raw_path} not found. Run collect_data.py first.")
        return

    records = load_records(raw_path)
    total_before = len(records)
    print(f"\nLoaded {total_before} records from {raw_path}")

    # Track statistics
    stats = {
        "total_before": total_before,
        "removed_spam": 0,
        "removed_low_quality": 0,
        "removed_corrupted": 0,
        "removed_empty_query": 0,
        "records_after": 0,
    }

    removal_reasons = Counter()
    removed_samples = []

    # ── Cleaning pipeline ──
    cleaned = []
    for record in records:
        reasons = []

        # 1. Check for corrupted records
        if is_corrupted(record):
            reasons.append("corrupted")
            stats["removed_corrupted"] += 1

        # 2. Check for empty/short user_query
        user_query = record.get("user_query", "")
        if not user_query or len(user_query.strip()) == 0:
            reasons.append("empty_query")
            stats["removed_empty_query"] += 1

        # 3. Normalize text
        record["user_query"] = normalize_text(user_query)
        record["root_cause"] = normalize_text(record.get("root_cause", ""))

        # 4. Check low quality
        if is_low_quality(record["user_query"]):
            reasons.append("low_quality")
            stats["removed_low_quality"] += 1

        # 5. Check spam
        if is_spam(record["user_query"]):
            reasons.append("spam")
            stats["removed_spam"] += 1

        if reasons:
            removal_reasons[tuple(reasons)] += 1
            if len(removed_samples) < 10:
                removed_samples.append({
                    "id": record.get("id", "unknown"),
                    "reasons": reasons,
                    "preview": record["user_query"][:100],
                })
        else:
            cleaned.append(record)

    stats["records_after"] = len(cleaned)
    stats["total_removed"] = total_before - len(cleaned)
    stats["removal_reasons"] = {str(k): v for k, v in removal_reasons.most_common()}
    stats["removed_samples"] = removed_samples

    # ── Per-source stats ──
    source_before = Counter()
    source_after = Counter()
    for r in records:
        st = r.get("metadata", {}).get("source_type", "unknown")
        source_before[st] += 1
    for r in cleaned:
        st = r.get("metadata", {}).get("source_type", "unknown")
        source_after[st] += 1

    stats["source_before"] = dict(source_before)
    stats["source_after"] = dict(source_after)

    # ── Text length stats after cleaning ──
    lengths = [len(r["user_query"]) for r in cleaned]
    if lengths:
        stats["text_length_stats"] = {
            "min": min(lengths),
            "max": max(lengths),
            "mean": round(sum(lengths) / len(lengths), 1),
            "median": sorted(lengths)[len(lengths) // 2],
        }

    print(f"\n--- Cleaning Results ---")
    print(f"Before: {stats['total_before']}")
    print(f"Removed: {stats['total_removed']}")
    print(f"  - Corrupted: {stats['removed_corrupted']}")
    print(f"  - Empty query: {stats['removed_empty_query']}")
    print(f"  - Low quality: {stats['removed_low_quality']}")
    print(f"  - Spam: {stats['removed_spam']}")
    print(f"After: {stats['records_after']}")
    print(f"Reduction: {100 * stats['total_removed'] / max(stats['total_before'], 1):.1f}%")

    # ── Save cleaned data ──
    cleaned_path = os.path.join(DATA_DIR, "cleaned_records.jsonl")
    with open(cleaned_path, "w") as f:
        for r in cleaned:
            f.write(json.dumps(r) + "\n")
    print(f"\nSaved {len(cleaned)} cleaned records to {cleaned_path}")

    # ── Save summary ──
    summary_path = os.path.join(DATA_DIR, "cleaned_data_summary.json")
    summary = {
        "pipeline_phase": "data_cleaning",
        "timestamp": datetime.now().isoformat(),
        **stats,
    }
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"Saved cleaning summary to {summary_path}")

    # ── Generate cleaning report ──
    report_lines = [
        "# Data Cleaning Report",
        "",
        f"**Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "## Summary",
        "",
        f"- **Records Before Cleaning**: {stats['total_before']}",
        f"- **Records After Cleaning**: {stats['records_after']}",
        f"- **Total Removed**: {stats['total_removed']} ({100*stats['total_removed']/max(stats['total_before'],1):.1f}%)",
        "",
        "## Removal Breakdown",
        "",
        "| Reason | Count |",
        "|--------|-------|",
        f"| Corrupted records | {stats['removed_corrupted']} |",
        f"| Empty/Near-empty queries | {stats['removed_empty_query']} |",
        f"| Low quality (short/non-informative) | {stats['removed_low_quality']} |",
        f"| Spam (promotional/repetitive) | {stats['removed_spam']} |",
        "",
        "## Removal Combinations",
        "",
        "| Reason Combination | Count |",
        "|-------------------|-------|",
    ]
    for reason_combo, count in removal_reasons.most_common():
        report_lines.append(f"| {' + '.join(reason_combo)} | {count} |")

    report_lines.extend([
        "",
        "## Per-Source Impact",
        "",
        "| Source Type | Before | After | Change |",
        "|------------|--------|-------|--------|",
    ])
    for st in sorted(source_before.keys()):
        before = source_before.get(st, 0)
        after = source_after.get(st, 0)
        change = after - before
        report_lines.append(f"| {st} | {before} | {after} | {change:+d} |")

    report_lines.extend([
        "",
        "## Text Length Statistics (After Cleaning)",
        "",
    ])
    if lengths:
        report_lines.append(f"- **Min length**: {stats['text_length_stats']['min']} chars")
        report_lines.append(f"- **Max length**: {stats['text_length_stats']['max']} chars")
        report_lines.append(f"- **Mean length**: {stats['text_length_stats']['mean']} chars")
        report_lines.append(f"- **Median length**: {stats['text_length_stats']['median']} chars")

    report_lines.extend([
        "",
        "## Cleaning Pipeline",
        "",
        "The cleaning pipeline processes records in the following order:",
        "",
        "1. **Corruption check**: Verify required fields exist and types are correct",
        "2. **Empty/near-empty filter**: Remove records with blank user_query",
        "3. **Text normalization**:",
        "   - Unicode NFC normalization",
        "   - Uniform line endings (\\\\n)",
        "   - Strip leading/trailing whitespace",
        "   - Collapse multiple spaces and blank lines",
        "4. **Low-quality filter**: Remove records under 10 characters or with <20% alphabetic content",
        "5. **Spam detection**: Check for excessive caps (>70% uppercase), repetitive chars, promotional patterns",
        "",
        "## Sample Removed Records",
        "",
    ])
    for s in removed_samples[:10]:
        report_lines.append(f"- **{s['id']}** ({' + '.join(s['reasons'])}): `{s['preview']}`")

    report_path = os.path.join(REPORTS_DIR, "cleaning_report.md")
    with open(report_path, "w") as f:
        f.write("\n".join(report_lines))
    print(f"Saved cleaning report to {report_path}")

    print(f"\n✅ Phase 3 complete!")
    return stats


if __name__ == "__main__":
    main()