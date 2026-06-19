#!/usr/bin/env bash
# build_real.sh — rebuild the benchmark from the LLM-extracted REAL records.
# Run AFTER: collect_data.py --live-full  &&  extract.py (with OPENROUTER_API_KEY).
# Produces a real-first hybrid 1,000 (tops up scarce cells from the synthetic
# reserve only where needed) + a real-only slice, both verified.
set -euo pipefail
cd "$(dirname "$0")"

echo "== clean / dedup / classify the real extracted records =="
python3 clean_data.py
python3 deduplicate.py
python3 classify.py
cp ../data/classified/classified_records.jsonl ../data/real/classified_real.jsonl
REAL=$(wc -l < ../data/real/classified_real.jsonl)
echo "real pool: $REAL"

echo "== real-only slice (informational verify) =="
cp ../data/real/classified_real.jsonl ../dataset/benchmark_dataset.real.jsonl
python3 verify.py --input dataset/benchmark_dataset.real.jsonl --label real_slice \
  --report ../reports/verification_real_slice.md \
  --metrics ../reports/metrics/verification_real_slice.json || true

echo "== merged real-first pool -> construct -> audit -> remediate -> verify =="
cat ../data/real/classified_real.jsonl ../data/classified/classified_synthetic.jsonl \
  > ../data/classified/classified_records.jsonl
python3 construct.py
python3 audit.py --input dataset/benchmark_dataset.v1.jsonl --label v1
python3 remediate.py
python3 verify.py --label benchmark_dataset

echo "== real share of final dataset =="
python3 - <<'PY'
import json, collections
r=[json.loads(l) for l in open('../dataset/benchmark_dataset.jsonl')]
real=[x for x in r if x['source_trace'].get('collection_method')=='live_scrape_extract']
print(f"final={len(r)} real={len(real)} ({100*len(real)/len(r):.0f}%) synthetic={len(r)-len(real)}")
print("difficulty:", dict(collections.Counter(x['difficulty'] for x in r)))
PY
echo "final sha256:"; sha256sum ../dataset/benchmark_dataset.jsonl