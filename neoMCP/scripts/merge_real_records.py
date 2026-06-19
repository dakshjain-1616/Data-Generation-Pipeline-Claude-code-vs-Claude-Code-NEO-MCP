#!/usr/bin/env python3
"""
One-time script: Strip synthetic padding from current benchmark_dataset.jsonl,
load new raw_records.jsonl, merge into merged_real_records.jsonl.
"""

import json
import os
import sys
from collections import Counter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DATASET_DIR = os.path.join(BASE_DIR, "dataset")


def load_jsonl(path):
    records = []
    with open(path, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def is_synthetic(record):
    """Check if a record is synthetic based on source_trace."""
    st = record.get("source_trace", {})
    if isinstance(st, dict):
        # Check for synthetic indicators in the dict
        if st.get("original_dataset") == "remediation_generated":
            return True
        if st.get("is_synthetic") is True:
            return True
    elif isinstance(st, str):
        # Old format - check if it looks like a remediation_generated trace
        if "remediation_generated" in st:
            return True
    
    # Also check metadata
    meta = record.get("metadata", {})
    if isinstance(meta, dict) and meta.get("is_synthetic") is True:
        return True
    
    return False


def has_real_provenance(record):
    """Check if a record has real provenance (not synthetic)."""
    st = record.get("source_trace", {})
    if isinstance(st, dict):
        original_id = st.get("original_id")
        # If original_id is explicitly null/None and original_dataset is remediation_generated, it's synthetic
        if original_id is None and st.get("original_dataset") == "remediation_generated":
            return False
        # If it has an original_id and no remediation_generated marker, it's real
        if original_id is not None and original_id != "":
            return True
        # If it has source_name/source_type/url fields, it's a real source_trace
        if st.get("source_name") and st.get("source_type"):
            return True
        return True  # Default: dict is probably real
    elif isinstance(st, str):
        # Old string traces are from real sources
        if "remediation_generated" not in st:
            return True
        return False
    return False


def main():
    print("=" * 60)
    print("Merge Real Records")
    print("=" * 60)

    # Step (a): Load current benchmark_dataset.jsonl, filter out synthetics
    benchmark_path = os.path.join(DATASET_DIR, "benchmark_dataset.jsonl")
    if os.path.exists(benchmark_path):
        old_records = load_jsonl(benchmark_path)
        print(f"Loaded {len(old_records)} records from benchmark_dataset.jsonl")
        
        real_from_old = [r for r in old_records if has_real_provenance(r)]
        synthetic_from_old = [r for r in old_records if not has_real_provenance(r)]
        print(f"  Real records: {len(real_from_old)}")
        print(f"  Synthetic records stripped: {len(synthetic_from_old)}")
    else:
        print(f"WARNING: {benchmark_path} not found.")
        real_from_old = []
        synthetic_from_old = []

    # Step (b): Load new raw_records.jsonl
    new_raw_path = os.path.join(DATA_DIR, "raw_records.jsonl")
    if os.path.exists(new_raw_path):
        new_records = load_jsonl(new_raw_path)
        print(f"\nLoaded {len(new_records)} records from raw_records.jsonl")
    else:
        print(f"ERROR: {new_raw_path} not found. Run collect_data.py first.")
        sys.exit(1)

    # Step (c): Merge
    existing_ids = set()
    merged = []

    # Add old real records (skip duplicates by id)
    for r in real_from_old:
        rid = r.get("id", "")
        if rid not in existing_ids:
            existing_ids.add(rid)
            merged.append(r)
        else:
            print(f"  Skipped duplicate ID from old: {rid}")

    # Add new records (skip duplicates by id)
    for r in new_records:
        rid = r.get("id", "")
        if rid not in existing_ids:
            existing_ids.add(rid)
            merged.append(r)
        else:
            print(f"  Skipped duplicate ID from new: {rid}")

    print(f"\n--- Merge Results ---")
    print(f"From old benchmark (real): {len(real_from_old)}")
    print(f"From new raw_records: {len(new_records)}")
    print(f"Total merged: {len(merged)}")

    # Count real provenance
    real_provenance = sum(1 for r in merged if has_real_provenance(r))
    synthetic_count = sum(1 for r in merged if is_synthetic(r))
    print(f"Records with real provenance: {real_provenance}")
    print(f"Records with synthetic indicators: {synthetic_count}")
    print(f"Qualifies: {'YES' if real_provenance >= 585 else f'NO (need >= 585, have {real_provenance})'}")

    # Source type distribution
    source_types = Counter()
    for r in merged:
        st = r.get("source_trace", {})
        if isinstance(st, dict):
            st_name = st.get("source_type", st.get("source_name", "unknown"))
        else:
            st_name = "string_trace"
        source_types[st_name] += 1
    
    print(f"\nSource type distribution:")
    for st, cnt in source_types.most_common():
        print(f"  {st}: {cnt}")

    # Save merged
    merged_path = os.path.join(DATA_DIR, "merged_real_records.jsonl")
    with open(merged_path, "w") as f:
        for r in merged:
            f.write(json.dumps(r) + "\n")
    print(f"\nSaved {len(merged)} merged records to {merged_path}")

    return merged


if __name__ == "__main__":
    merged = main()