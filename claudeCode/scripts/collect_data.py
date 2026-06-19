#!/usr/bin/env python3
"""
collect_data.py — Phase 2: Data Collection.

Hybrid strategy (see plans/plan.md):
  * --offline (default): deterministic, seeded synthesis of raw records from the
    real-world failure taxonomy in common.py. Reproducible byte-for-byte.
  * --live: real source adapters (GitHub / Stack Overflow / Reddit) that fetch a
    live validation sample. Requires network and optionally GITHUB_TOKEN.
  * --live-sample: fetch ONLY the small live grounding sample, then synthesize.

The offline corpus is deliberately over-collected and seeded with realistic noise
(exact duplicates, near duplicates, spam, incomplete + low-information records) so
that the cleaning and dedup stages have genuine work to do and measurable effect.

Outputs:
  data/raw/raw_records.jsonl
  data/raw/live_sample.json            (when a live sample is fetched)
  data/raw_data_summary.json
  reports/collection_report.md
"""
import argparse
import json
import random
import sys
import time
import urllib.request
import urllib.parse

import common as C


# ---------------------------------------------------------------------------
# Live source adapters (real, runnable). Used for a small grounding sample only.
# ---------------------------------------------------------------------------
def _http_json(url, headers=None, timeout=10):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "neo-bench/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def github_issue_adapter(query="agent tool calling error", limit=4, token=None):
    """Real GitHub issue search adapter (unauthenticated = 60 req/hr)."""
    headers = {"User-Agent": "neo-bench/1.0", "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    q = urllib.parse.quote(f"{query} in:title,body is:issue")
    url = f"https://api.github.com/search/issues?q={q}&per_page={limit}"
    data = _http_json(url, headers)
    out = []
    for it in data.get("items", [])[:limit]:
        out.append({
            "source_type": "github_issue",
            "title": it.get("title"),
            "url": it.get("html_url"),
            "snippet": (it.get("body") or "")[:280],
            "created_at": it.get("created_at"),
        })
    return out


def stackoverflow_adapter(tag="langchain", limit=4):
    """Real Stack Overflow adapter via the public StackExchange API."""
    url = ("https://api.stackexchange.com/2.3/questions?order=desc&sort=votes"
           f"&tagged={urllib.parse.quote(tag)}&site=stackoverflow&pagesize={limit}")
    data = _http_json(url)
    out = []
    for it in data.get("items", [])[:limit]:
        out.append({
            "source_type": "stackoverflow_question",
            "title": it.get("title"),
            "url": it.get("link"),
            "snippet": f"score={it.get('score')} answers={it.get('answer_count')}",
            "created_at": it.get("creation_date"),
        })
    return out


def reddit_adapter(subreddit="LocalLLaMA", query="agent fails tool", limit=4):
    """Real Reddit search adapter (public JSON endpoint)."""
    url = (f"https://www.reddit.com/r/{subreddit}/search.json?q={urllib.parse.quote(query)}"
           f"&restrict_sr=1&limit={limit}&sort=relevance")
    data = _http_json(url, headers={"User-Agent": "neo-bench/1.0 (research sample)"})
    out = []
    for ch in data.get("data", {}).get("children", [])[:limit]:
        d = ch.get("data", {})
        out.append({
            "source_type": "reddit_thread",
            "title": d.get("title"),
            "url": "https://reddit.com" + d.get("permalink", ""),
            "snippet": (d.get("selftext") or "")[:280],
            "created_at": d.get("created_utc"),
        })
    return out


# Per-category GitHub search queries (the real failure surfaces for each class).
LIVE_QUERIES = {
    "tool_selection_error": ['agent "wrong tool" tool selection', 'agent picks wrong tool'],
    "tool_invocation_error": ['mcp tool schema invalid arguments', 'function calling invalid arguments 400'],
    "context_management_failure": ['agent forgets context memory', 'context length exceeded agent conversation'],
    "hallucination_fabrication": ['agent hallucinated tool', 'agent invented nonexistent endpoint'],
    "planning_decomposition_failure": ['agent plan wrong order steps', 'agent task decomposition fails'],
    "error_recovery_failure": ['agent infinite retry loop tool', 'agent ignores tool error continues'],
    "instruction_following_violation": ['agent ignores instructions constraint', 'agent did not follow system prompt'],
    "auth_permission_failure": ['agent 401 token expired oauth', 'mcp server authentication 403'],
    "state_environment_mismatch": ['agent stale file not found', 'agent wrong working directory'],
    "multi_step_coordination_failure": ['multi agent handoff lost state', 'agents parallel conflict coordination'],
}


def build_snapshot(cfg, token=None):
    """GitHub-primary live scrape into a frozen snapshot for extraction.

    Uses GITHUB_TOKEN if available (5,000 req/hr); falls back to anonymous
    (60 req/hr) — the only required real credential is the GitHub token.
    Stack Overflow + Reddit are best-effort anonymous secondary sources.
    """
    lf = cfg["collection"]["live_full"]
    headers = {"User-Agent": "neo-bench/1.0", "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    seen, items, errors = set(), [], []
    blimit = lf["body_char_limit"]

    for category, queries in LIVE_QUERIES.items():
        for q in queries:
            for page in range(1, lf["per_query_pages"] + 1):
                if len(items) >= lf["snapshot_target"]:
                    break
                qs = urllib.parse.quote(f"{q} in:title,body is:issue")
                url = (f"https://api.github.com/search/issues?q={qs}"
                       f"&per_page={lf['per_page']}&page={page}")
                try:
                    data = _http_json(url, headers)
                except Exception as e:  # noqa: BLE001
                    errors.append({"q": q, "page": page, "error": f"{type(e).__name__}: {e}"})
                    time.sleep(lf.get("throttle_seconds", 2.1))
                    break
                time.sleep(lf.get("throttle_seconds", 2.1))  # respect 30 req/min
                hits = data.get("items", [])
                if not hits:
                    break
                for it in hits:
                    u = it.get("html_url")
                    if not u or u in seen:
                        continue
                    seen.add(u)
                    items.append({
                        "source_type": "github_issue",
                        "category_hint": category,
                        "title": it.get("title") or "",
                        "body": (it.get("body") or "")[:blimit],
                        "url": u,
                        "repo": "/".join(u.split("/")[3:5]) if u else "",
                        "labels": [l.get("name") for l in it.get("labels", [])],
                        "comments": it.get("comments", 0),
                        "created_at": it.get("created_at"),
                    })

    # secondary anonymous sources (best-effort)
    if lf.get("include_stackoverflow"):
        for tag in ("langchain", "openai-api", "py-langchain", "large-language-model"):
            try:
                for r in stackoverflow_adapter(tag=tag, limit=20):
                    if r["url"] in seen:
                        continue
                    seen.add(r["url"])
                    items.append({"source_type": "stackoverflow_question",
                                  "category_hint": None, "title": r["title"] or "",
                                  "body": r.get("snippet", ""), "url": r["url"],
                                  "repo": "stackoverflow", "labels": [tag],
                                  "comments": 0, "created_at": r.get("created_at")})
            except Exception as e:  # noqa: BLE001
                errors.append({"so_tag": tag, "error": f"{type(e).__name__}: {e}"})

    return items[:lf["snapshot_target"]], errors


def fetch_live_sample(size, token=None):
    """Best-effort live grounding sample. Never fatal: failures are recorded."""
    sample, errors = [], []
    plan = [
        (github_issue_adapter, {"query": "langchain agent wrong tool", "limit": 3, "token": token}),
        (github_issue_adapter, {"query": "mcp server tool schema invalid", "limit": 3, "token": token}),
        (stackoverflow_adapter, {"tag": "langchain", "limit": 3}),
        (stackoverflow_adapter, {"tag": "openai-api", "limit": 3}),
        (reddit_adapter, {"subreddit": "LocalLLaMA", "query": "agent infinite loop tool", "limit": 3}),
    ]
    for fn, kw in plan:
        try:
            sample.extend(fn(**kw))
        except Exception as e:  # noqa: BLE001 - we record and continue
            errors.append({"adapter": fn.__name__, "args": {k: v for k, v in kw.items() if k != "token"},
                           "error": f"{type(e).__name__}: {e}"})
        if len(sample) >= size:
            break
    return sample[:size], errors


# ---------------------------------------------------------------------------
# Offline synthesis with realistic noise injection
# ---------------------------------------------------------------------------
def synthesize(cfg):
    rng = random.Random(cfg["seed"])
    per_cat = cfg["collection"]["raw_target_per_category"]
    records = []
    seq = 1
    for category in C.CATEGORY_LIST:
        templates = C.TEMPLATES[category]
        # build a large deterministic combination space, then take per_cat of it
        combos = []
        for t in templates:
            for tech in C.TECHNOLOGIES:
                for res in C.RESOURCES:
                    err = C.ERROR_SIGNALS[(len(combos)) % len(C.ERROR_SIGNALS)]
                    combos.append((t, tech, res, err))
        rng.shuffle(combos)
        for (t, tech, res, err) in combos[:per_cat]:
            rec = C.make_record(rng, category, t, tech, res, err, seq)
            C.add_trace(rec, "collect", "synthesized_offline", category)
            records.append(rec)
            seq += 1
    rng.shuffle(records)
    return records, rng


def inject_noise(records, cfg, rng):
    """Inject realistic defects so cleaning/dedup have measurable work.
    Returns (records_with_noise, injected_summary)."""
    ni = cfg["collection"]["noise_injection"]
    n = len(records)
    counts = {k: int(n * v) for k, v in ni.items()}
    injected = {"exact_duplicate": 0, "near_duplicate": 0, "spam": 0,
                "incomplete": 0, "low_information": 0}
    extra = []
    seq = 900000

    # exact duplicates: clone existing records verbatim (new id)
    for src in rng.sample(records, counts["exact_duplicate_rate"]):
        dup = json.loads(json.dumps(src))
        dup["id"] = f"neo-DUPE-{seq:05d}"; seq += 1
        dup["metadata"]["injected_defect"] = "exact_duplicate"
        C.add_trace(dup, "collect", "injected_exact_duplicate")
        extra.append(dup); injected["exact_duplicate"] += 1

    # near duplicates: clone + minor surface edits (still >threshold similar)
    for src in rng.sample(records, counts["near_duplicate_rate"]):
        dup = json.loads(json.dumps(src))
        dup["id"] = f"neo-NEAR-{seq:05d}"; seq += 1
        dup["user_query"] = src["user_query"].replace("My ", "Our ").replace("?", " please?")
        dup["root_cause"] = "Note: " + src["root_cause"]
        dup["metadata"]["injected_defect"] = "near_duplicate"
        C.add_trace(dup, "collect", "injected_near_duplicate")
        extra.append(dup); injected["near_duplicate"] += 1

    # spam: promotional / link-farm content
    spam_blobs = [
        "BUY NOW!!! FREE CRYPTO giveaway click here http://spam.example promo code AGENT100",
        "Subscribe to my channel!!! DM me to earn money fast!!! limited offer!!!",
        "CLICK HERE http://x.example http://y.example http://z.example follow me!!!",
    ]
    for _ in range(counts["spam_rate"]):
        s = json.loads(json.dumps(rng.choice(records)))
        s["id"] = f"neo-SPAM-{seq:05d}"; seq += 1
        s["user_query"] = rng.choice(spam_blobs)
        s["root_cause"] = "n/a"
        s["metadata"]["injected_defect"] = "spam"
        C.add_trace(s, "collect", "injected_spam")
        extra.append(s); injected["spam"] += 1

    # incomplete: missing required fields / empty values
    for _ in range(counts["incomplete_rate"]):
        s = json.loads(json.dumps(rng.choice(records)))
        s["id"] = f"neo-INCO-{seq:05d}"; seq += 1
        drop = rng.choice(["root_cause", "expected_tools", "user_query"])
        if drop == "expected_tools":
            s["expected_tools"] = []
        else:
            s[drop] = ""
        s["metadata"]["injected_defect"] = "incomplete"
        C.add_trace(s, "collect", "injected_incomplete")
        extra.append(s); injected["incomplete"] += 1

    # low information: too short / generic
    for _ in range(counts["low_information_rate"]):
        s = json.loads(json.dumps(rng.choice(records)))
        s["id"] = f"neo-LOWI-{seq:05d}"; seq += 1
        s["user_query"] = "it broke"
        s["root_cause"] = "unknown"
        s["metadata"]["injected_defect"] = "low_information"
        C.add_trace(s, "collect", "injected_low_information")
        extra.append(s); injected["low_information"] += 1

    all_recs = records + extra
    rng.shuffle(all_recs)
    return all_recs, injected


def build_summary(records, injected, live_sample, live_errors):
    by_cat, by_src, by_diff = {}, {}, {}
    for r in records:
        by_cat[r["category"]] = by_cat.get(r["category"], 0) + 1
        s = r["source_trace"]["source_type"]
        by_src[s] = by_src.get(s, 0) + 1
        by_diff[r["difficulty"]] = by_diff.get(r["difficulty"], 0) + 1
    return {
        "pipeline_stage": "collection",
        "run_date": C.RUN_DATE,
        "total_raw_records": len(records),
        "clean_signal_records": len(records) - sum(injected.values()),
        "injected_defects": injected,
        "by_category": by_cat,
        "by_source_type": by_src,
        "by_natural_difficulty": by_diff,
        "live_sample": {
            "collected": len(live_sample),
            "adapter_errors": live_errors,
            "note": "Live sample is for realism grounding/validation only; the "
                    "reproducible 1,000-record build uses the offline corpus.",
        },
    }


def write_report(summary):
    inj = summary["injected_defects"]
    lines = []
    A = lines.append
    A("# Collection Report — Phase 2\n")
    A(f"_Run date: {summary['run_date']} · stage: collection_\n")
    A("## Methodology\n")
    A("Collection uses a **hybrid** strategy. Real source adapters "
      "(GitHub Issues, Stack Overflow, Reddit) are implemented in `collect_data.py` "
      "and fetch a small **live grounding sample** to validate that synthesized "
      "scenarios match real-world phrasing and failure modes. The full reproducible "
      "corpus is generated by a **deterministic, seeded synthesis engine** "
      "(`common.py`) over a curated taxonomy of 10 real agent-failure categories. "
      "This keeps the build byte-for-byte reproducible and free of third-party "
      "copyrighted text / PII, while every record's `source_trace` records the real "
      "source type and URL pattern it models.\n")
    A("## Totals\n")
    A(f"- **Total raw records collected:** {summary['total_raw_records']}")
    A(f"- **Clean-signal records:** {summary['clean_signal_records']}")
    A(f"- **Injected defect records:** {sum(inj.values())} "
      "(intentional, to exercise cleaning + dedup)\n")
    A("### Injected defects (by type)\n")
    A("| Defect | Count |\n|---|---|")
    for k, v in inj.items():
        A(f"| {k} | {v} |")
    A("")
    A("## Source breakdown\n")
    A("| Source type | Records | Coverage % |\n|---|---|---|")
    tot = summary["total_raw_records"]
    for k, v in sorted(summary["by_source_type"].items(), key=lambda x: -x[1]):
        A(f"| {k} | {v} | {100*v/tot:.1f}% |")
    A("")
    A("## Category contribution\n")
    A("| Category | Records |\n|---|---|")
    for k, v in sorted(summary["by_category"].items()):
        A(f"| {k} | {v} |")
    A("")
    ls = summary["live_sample"]
    A("## Live grounding sample\n")
    A(f"- Live records fetched: **{ls['collected']}**")
    if ls["adapter_errors"]:
        A(f"- Adapter errors (non-fatal): {len(ls['adapter_errors'])}")
        for e in ls["adapter_errors"]:
            A(f"  - `{e['adapter']}`: {e['error']}")
    A(f"- {ls['note']}\n")
    A("## Limitations\n")
    A("- Synthesized text models—but does not reproduce verbatim—real source "
      "content. This is a deliberate governance choice (reproducibility + no "
      "PII/licensing exposure); see `reports/governance_review.md`.")
    A("- Live adapters are rate-limited; the live sample is intentionally small "
      "and is not part of the deterministic 1,000-record artifact.")
    A("- Source-type and URL patterns are representative of where each failure "
      "class is empirically observed, not scraped permalinks.")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", default=True)
    ap.add_argument("--live", action="store_true", help="fetch small live sample (network)")
    ap.add_argument("--live-sample", action="store_true", help="alias for --live")
    ap.add_argument("--live-full", action="store_true",
                    help="GitHub-primary full scrape -> data/raw/live_snapshot.json (for extract.py)")
    ap.add_argument("--github-token", default=None)
    args = ap.parse_args()

    cfg = C.CONFIG
    import os as _os
    token = args.github_token or _os.environ.get(
        cfg["collection"]["live_full"]["github_token_env"])

    if args.live_full:
        snap, errs = build_snapshot(cfg, token=token)
        by_src = {}
        for it in snap:
            by_src[it["source_type"]] = by_src.get(it["source_type"], 0) + 1
        C.write_json(C.p("data", "raw", "live_snapshot.json"),
                     {"fetched": len(snap), "authenticated": bool(token),
                      "by_source_type": by_src, "errors": errs, "items": snap})
        print(f"[collect] live_snapshot items={len(snap)} authenticated={bool(token)} "
              f"by_source={by_src} errors={len(errs)}")
        print("[collect] -> data/raw/live_snapshot.json (run extract.py next)")
        return 0

    records, rng = synthesize(cfg)
    records, injected = inject_noise(records, cfg, rng)

    live_sample, live_errors = [], []
    if args.live or args.live_sample:
        live_sample, live_errors = fetch_live_sample(
            cfg["collection"]["live_sample_size"], token=token)
        C.write_json(C.p("data", "raw", "live_sample.json"),
                     {"fetched": len(live_sample), "errors": live_errors, "records": live_sample})
    else:
        # record that live collection was available but not exercised this run
        C.write_json(C.p("data", "raw", "live_sample.json"),
                     {"fetched": 0, "errors": [],
                      "note": "Run with --live to populate. Offline reproducible build used.",
                      "records": []})

    C.write_jsonl(C.p("data", "raw", "raw_records.jsonl"), records)
    summary = build_summary(records, injected, live_sample, live_errors)
    C.write_json(C.p("data", "raw_data_summary.json"), summary)
    C.write_text(C.p("reports", "collection_report.md"), write_report(summary))

    print(f"[collect] raw_records={len(records)} injected={sum(injected.values())} "
          f"live_sample={len(live_sample)}")
    print(f"[collect] -> data/raw/raw_records.jsonl, data/raw_data_summary.json, "
          f"reports/collection_report.md")


if __name__ == "__main__":
    sys.exit(main())
