#!/usr/bin/env bash
# run_pipeline.sh — reproducible end-to-end build of the neo-agent-failure-benchmark.
# Deterministic: same seed (pipeline_config.json) => byte-identical dataset.
#
# Usage:
#   ./run_pipeline.sh            # offline reproducible build (default)
#   ./run_pipeline.sh --live     # also fetch the live grounding sample
set -euo pipefail
cd "$(dirname "$0")"

LIVE_FLAG="${1:-}"

echo "== Phase 2: collect ==";      python3 collect_data.py ${LIVE_FLAG}
echo "== Phase 3: clean ==";        python3 clean_data.py
echo "== Phase 4: deduplicate ==";  python3 deduplicate.py
echo "== Phase 5: classify ==";     python3 classify.py
echo "== Phase 6: construct v1 =="; python3 construct.py
echo "== Phase 7+8: audit v1 ==";   python3 audit.py --input dataset/benchmark_dataset.v1.jsonl --label v1
echo "== Phase 9: remediate ==";    python3 remediate.py
echo "== Phase 10: verify ==";      python3 verify.py

echo
echo "Final dataset sha256:"
sha256sum ../dataset/benchmark_dataset.jsonl
