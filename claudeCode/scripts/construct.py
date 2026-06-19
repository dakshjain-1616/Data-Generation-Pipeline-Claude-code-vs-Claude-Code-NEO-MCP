#!/usr/bin/env python3
"""
construct.py — Phase 6: Dataset Construction (candidate v1).

Builds a 1,000-record candidate that hits the difficulty target EXACTLY
(300 easy / 500 medium / 200 hard) using a difficulty-quota selection. Category
balance is intentionally left to fall where the pool lands (naive selection), so
the downstream coverage/gap/remediation loop operates on a *real* imbalance
rather than a staged one.

Determinism: seed = config.seed + 1. Same input pool ⇒ identical v1 + reserve.

Outputs:
  dataset/benchmark_dataset.v1.jsonl
  data/reserve_pool.jsonl
  reports/metrics/construction_state.json
"""
import random
import sys
import common as C


def main():
    cfg = C.CONFIG
    seed = cfg["seed"] + 1
    rng = random.Random(seed)
    pool = C.read_jsonl(C.p("data", "classified", "classified_records.jsonl"))

    targets = {
        "easy": int(round(cfg["targets"]["final_records"] *
                          cfg["targets"]["difficulty_distribution"]["easy"])),
        "medium": int(round(cfg["targets"]["final_records"] *
                            cfg["targets"]["difficulty_distribution"]["medium"])),
        "hard": int(round(cfg["targets"]["final_records"] *
                          cfg["targets"]["difficulty_distribution"]["hard"])),
    }
    assert sum(targets.values()) == cfg["targets"]["final_records"], targets

    buckets = {"easy": [], "medium": [], "hard": []}
    for r in pool:
        buckets[r["difficulty"]].append(r)
    # Real-first preference: within each difficulty bucket, put live-scraped
    # (real) records ahead of synthetic ones so construction maximizes real
    # share. Each provenance group is independently seed-shuffled (deterministic).
    def _is_real(r):
        return r["source_trace"].get("collection_method") == "live_scrape_extract"
    for d in buckets:
        if len(buckets[d]) < targets[d]:
            raise SystemExit(f"insufficient {d} records: have {len(buckets[d])}, "
                             f"need {targets[d]}")
        real = [r for r in buckets[d] if _is_real(r)]
        synth = [r for r in buckets[d] if not _is_real(r)]
        rng.shuffle(real)
        rng.shuffle(synth)
        buckets[d] = real + synth

    v1, reserve = [], []
    for d, t in targets.items():
        sel = buckets[d][:t]
        rest = buckets[d][t:]
        for r in sel:
            r.setdefault("metadata", {})["construction"] = {
                "selected_in": "v1", "method": "difficulty_quota_naive", "seed": seed}
            C.add_trace(r, "construct", "selected_v1", d)
            v1.append(r)
        for r in rest:
            r.setdefault("metadata", {})["construction"] = {
                "selected_in": "reserve", "seed": seed}
            reserve.append(r)

    # category distribution of v1
    by_cat = {}
    for r in v1:
        by_cat[r["category"]] = by_cat.get(r["category"], 0) + 1

    state = {
        "pipeline_stage": "construction_v1",
        "run_date": C.RUN_DATE,
        "seed": seed,
        "pipeline_config": {
            "seed_root": cfg["seed"],
            "difficulty_targets": targets,
            "selection_method": "difficulty_quota_naive (category-agnostic)",
            "deterministic_controls": [
                "fixed seed per stage", "stable sort + seeded shuffle",
                "no wallclock timestamps (run_date is config-fixed)",
                "content-hash identity", "ordered category/template iteration",
            ],
        },
        "v1_size": len(v1),
        "reserve_size": len(reserve),
        "v1_by_category": by_cat,
        "v1_by_difficulty": targets,
    }
    C.write_jsonl(C.p("dataset", "benchmark_dataset.v1.jsonl"), v1)
    C.write_jsonl(C.p("data", "reserve_pool.jsonl"), reserve)
    C.write_json(C.p("reports", "metrics", "construction_state.json"), state)
    print(f"[construct] v1={len(v1)} reserve={len(reserve)} "
          f"difficulty={targets} cats={sorted(by_cat.items())}")


if __name__ == "__main__":
    sys.exit(main())
