#!/usr/bin/env python3
"""
Targeted expansion collection for dataset construction.
Collects MORE records from existing HF sources (beyond initial 1000)
and adds new targeted sources for deficient categories.
"""

import hashlib
import json
import os
import random
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime

import numpy as np
from datasets import load_dataset

random.seed(42)
np.random.seed(42)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

OFF_TOPIC_SUBREDDITS = {
    "AskOldPeople", "AskDocs", "AskAnAmerican", "NoStupidQuestions", "ask",
    "AskReddit", "AskHistorians", "AskScience", "explainlikeimfive",
    "relationships", "relationship_advice", "dating_advice", "personalfinance",
    "legaladvice", "cooking", "food", "travel", "pics", "funny", "gaming",
    "movies", "television", "music", "art", "books", "aww", "mildlyinteresting",
    "todayilearned", "showerthoughts", "lifehacks", "DIY", "crafts",
}

TRANSLATION_REQUIRED_LABELS = {"*english-please", "translation-required-spanish",
    "translation-required-portuguese-brazil", "translation-required-japanese",
    "translation-required-german", "translation-required-french",
    "translation-required-chinese", "translation-required-russian",
    "translation-required-italian", "translation-required-korean",
    "translation-required-dutch", "translation-required"}

# ── Category keywords for targeted collection ──
CATEGORY_KEYWORDS = {
    "context_mismanagement": [
        "context window", "memory leak", "state management", "session expired",
        "token limit", "context overflow", "forgot", "lost state", "global variable",
        "shared state", "connection pool", "resource leak", "file descriptor",
        "recursion", "stack overflow", "memory growth", "unbounded",
    ],
    "tool_misuse": [
        "wrong command", "wrong tool", "incorrect parameter", "missing argument",
        "wrong flag", "by mistake", "accidentally", "should have used",
        "confused between", "wrong function", "misuse", "wrong option",
        "typo in command", "wrong syntax", "incorrect usage",
    ],
    "workflow_orchestration": [
        "pipeline", "workflow", "orchestration", "ci/cd", "ci cd",
        "deployment pipeline", "airflow", "dag", "step sequence",
        "race condition", "build order", "stage", "parallel execution",
        "concurrent", "deadlock", "circular", "rollback", "migration",
        "container orchestration", "kubernetes", "load balancer",
    ],
    "performance_hallucination": [
        "performance issue", "slow query", "memory leak", "high latency",
        "bottleneck", "N+1", "timeout", "hang", "freeze", "unresponsive",
        "OOM", "out of memory", "cache miss", "garbage collection",
        "algorithmic complexity", "slow performance", "degradation",
        "throughput", "concurrent users", "scalability",
    ],
    "configuration_errors": [
        "configuration error", "config typo", "wrong setting", "environment variable",
        "dockerfile", "docker-compose", "nginx config", "yaml syntax",
        "path not found", "permission denied", "misconfiguration",
        "SSL certificate", "firewall rule", "cron expression",
        "configuration mistake", "wrong path", "incorrect setting",
    ],
    "security_auth": [
        "security vulnerability", "authentication error", "auth failed",
        "permission denied", "access denied", "password leak", "token expired",
        "OAuth", "JWT", "CORS", "CSRF", "XSS", "SQL injection",
        "credential", "secret", "encryption", "SSL/TLS", "certificate error",
        "login failed", "unauthorized", "privilege escalation",
    ],
    "dependency_issues": [
        "dependency conflict", "version mismatch", "import error",
        "package not found", "module not found", "pip install failed",
        "npm error", "dependency resolution", "incompatible version",
        "breaking change", "upgrade broke", "transitive dependency",
        "requirements.txt", "package.json", "version incompatibility",
    ],
}


def clean_html(raw_text):
    if not raw_text:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw_text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def compute_content_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def is_off_topic_reddit(subreddit):
    if not subreddit:
        return False
    sub = subreddit.strip().lower().replace("r/", "")
    for bad in OFF_TOPIC_SUBREDDITS:
        if sub == bad.lower() or sub.startswith(bad.lower()):
            return True
    return False


def has_translation_label(labels_str):
    if not labels_str:
        return False
    labels_lower = labels_str.lower()
    for tl in TRANSLATION_REQUIRED_LABELS:
        if tl.lower() in labels_lower:
            return True
    return False


def make_source_trace(source_name, source_type, source_id, source_row):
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
    return {
        "source_type": source_type,
        "source_id": source_id,
        "source_name": source_name,
        "url": url,
        "original_dataset": original_dataset,
        "is_synthetic": is_synthetic,
    }


def make_record(source_name, source_type, source_row, idx):
    if source_name == "github_issues":
        raw_content = clean_html(f"{source_row.get('title', '')} — {source_row.get('body', '')}")
    elif source_name == "stackoverflow":
        body = clean_html(source_row.get("body", ""))
        raw_content = clean_html(f"{source_row.get('title', '')} — {body}")
    elif source_name == "reddit_qa":
        raw_content = clean_html(f"{source_row.get('question', '')} — {source_row.get('comment', '')}")
    else:
        raw_content = ""

    content_hash = compute_content_hash(raw_content)
    source_trace = make_source_trace(source_name, source_type, idx, source_row)

    user_query = raw_content
    if len(user_query) > 2000:
        user_query = user_query[:2000] + "..."

    return {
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
            "version": "2.0-expand",
        },
        "source_trace": source_trace,
    }


def text_matches_target_categories(text):
    """Check if text likely belongs to any deficient category."""
    text_lower = text.lower()
    for cat, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in text_lower:
                return cat
    return None


def pass_relevance_gate(source_name, source_row):
    if source_name == "reddit_qa":
        sub = source_row.get("sub", "")
        if is_off_topic_reddit(sub):
            return False, f"off_topic_subreddit:{sub}"
        question = source_row.get("question", "") or ""
        comment = source_row.get("comment", "") or ""
        combined = question + " " + comment
        technical_keywords = [
            "error", "bug", "fail", "crash", "exception", "code", "script",
            "python", "java", "javascript", "api", "server", "database",
            "deploy", "build", "compile", "install", "config", "docker",
            "kubernetes", "linux", "terminal", "command",
            "function", "method", "library", "package", "dependency",
            "version", "update", "migration", "permission",
            "access", "login", "auth", "token", "ssl",
            "404", "500", "timeout", "connection", "network", "port",
            "memory", "disk", "cpu", "performance", "slow", "hang",
            "format", "parse", "json", "xml", "csv", "encoding",
            "compile", "runtime", "syntax", "typeerror", "valueerror",
            "keyerror", "importerror", "programming", "software",
        ]
        if not any(kw in combined.lower() for kw in technical_keywords):
            return False, f"non_technical_content"
    return True, ""


def collect_targeted(source_name, config):
    """Collect records with preference for deficient category keywords."""
    dataset_id = config["dataset_id"]
    split = config["split"]
    max_records = config["max_records"]
    source_type = config["source_type"]
    expand_factor = config.get("expand_factor", 1)

    print(f"  Loading {dataset_id} (split={split})...")
    ds = load_dataset(dataset_id, split=split, streaming=True)

    records = []
    skipped_count = 0
    skip_reasons = Counter()
    cat_hits = Counter()

    max_to_scan = max_records * 3  # Scan up to 3x to find targeted content

    for i, row in enumerate(ds):
        if len(records) >= max_records * expand_factor:
            break
        if i >= max_to_scan * expand_factor:
            print(f"  Reached scan limit ({max_to_scan * expand_factor} rows) with {len(records)} records")
            break

        # Relevance gate
        passes, reason = pass_relevance_gate(source_name, row)
        if not passes:
            skipped_count += 1
            skip_reasons[reason] += 1
            continue

        # Build text for keyword matching
        if source_name == "github_issues":
            text = f"{row.get('title', '')} {row.get('body', '')}"
        elif source_name == "stackoverflow":
            text = f"{row.get('title', '')} {clean_html(row.get('body', ''))}"
        elif source_name == "reddit_qa":
            text = f"{row.get('question', '')} {row.get('comment', '')}"
        else:
            text = ""

        text_clean = clean_html(text)

        matched_cat = text_matches_target_categories(text_clean)
        if matched_cat:
            cat_hits[matched_cat] += 1

        record = make_record(source_name, source_type, row, i)
        records.append(record)

        if (i + 1) % 500 == 0:
            print(f"    ... scanned {i+1}, collected {len(records)} (cat hits: {dict(cat_hits.most_common(5))})")

    print(f"  Collected {len(records)} records from {source_name} (skipped {skipped_count})")
    print(f"  Category keyword hits: {dict(cat_hits.most_common(10))}")
    return records, skip_reasons


def add_new_source(source_config):
    """Try to load from a new HF dataset source."""
    try:
        dataset_id = source_config["dataset_id"]
        split = source_config.get("split", "train")
        source_name = source_config["source_name"]
        source_type = source_config["source_type"]
        max_records = source_config.get("max_records", 500)

        print(f"  Loading NEW source {dataset_id} ({source_type})...")
        ds = load_dataset(dataset_id, split=split, streaming=True)

        records = []
        for i, row in enumerate(ds):
            if len(records) >= max_records:
                break

            content = source_config.get("content_fn", lambda r: str(r))(row)
            if not content or len(content.strip()) < 20:
                continue

            content_hash = compute_content_hash(content)
            source_trace = {
                "source_type": source_type,
                "source_id": str(i),
                "source_name": source_name,
                "url": "",
                "original_dataset": source_name,
                "is_synthetic": False,
            }

            user_query = content[:2000] if len(content) > 2000 else content

            record = {
                "id": f"AGENT-FAIL-{source_name[:3].upper()}-{i:04d}",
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
                    "version": "2.0-expand",
                },
                "source_trace": source_trace,
            }
            records.append(record)

        print(f"  Collected {len(records)} records from NEW source {source_name}")
        return records
    except Exception as e:
        print(f"  ERROR loading new source {source_config.get('dataset_id', '')}: {e}")
        return []


def main():
    print("=" * 60)
    print("Targeted Collection Expansion for Deficient Categories")
    print("=" * 60)

    # ── Existing sources with expanded limits ──
    EXISTING_SOURCES = [
        {
            "name": "github_issues",
            "dataset_id": "sharjeelyunus/github-issues-dataset",
            "split": "train",
            "source_type": "GitHub Issues",
            "max_records": 1000,
            "expand_factor": 2,  # Collect up to 2000 more
        },
        {
            "name": "stackoverflow",
            "dataset_id": "pacovaldez/stackoverflow-questions",
            "split": "train",
            "source_type": "Stack Overflow",
            "max_records": 1000,
            "expand_factor": 2,
        },
        {
            "name": "reddit_qa",
            "dataset_id": "pinecone/reddit-qa",
            "split": "train",
            "source_type": "Reddit QA",
            "max_records": 1000,
            "expand_factor": 2,
        },
    ]

    # ── New targeted sources for deficient categories ──
    NEW_SOURCES = [
        {
            "dataset_id": "real-bug-fixes/real_bug_fixes_dataset",
            "split": "train",
            "source_name": "bug_fixes",
            "source_type": "GitHub Bug Fixes",
            "max_records": 300,
            "content_fn": lambda r: f"{r.get('title', '')} — {r.get('description', r.get('body', ''))}",
        },
        {
            "dataset_id": "bigcode/the-stack-dedup",
            "split": "train",
            "source_name": "stack_code",
            "source_type": "Code Stack",
            "max_records": 200,
            "content_fn": lambda r: r.get("content", "")[:2000],
        },
    ]

    # Check existing classified records to estimate deficit
    existing_classified_path = os.path.join(DATA_DIR, "classified_records.jsonl")
    existing_ids = set()
    existing_cats = Counter()
    if os.path.exists(existing_classified_path):
        with open(existing_classified_path) as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    existing_ids.add(r.get("content_hash", ""))
                    existing_cats[r.get("category", "")] += 1
        print(f"\nExisting classified pool: {len(existing_ids)} records")
        print(f"  Category distribution: {dict(existing_cats.most_common())}")

    # Current deficits
    deficits = {}
    target = 100
    for cat in ["api_integration", "tool_misuse", "context_mismanagement",
                "configuration_errors", "error_handling", "dependency_issues",
                "data_processing", "security_auth", "performance_hallucination",
                "workflow_orchestration"]:
        current = existing_cats.get(cat, 0)
        if current < target:
            deficits[cat] = target - current
    total_deficit = sum(deficits.values())
    print(f"\nEstimated deficit: {total_deficit} records across {len(deficits)} categories")
    for cat, d in sorted(deficits.items()):
        print(f"  {cat}: need {d} more")

    # ── Collect from existing sources with expanded limits ──
    all_new_records = []
    total_skipped = Counter()

    for source in EXISTING_SOURCES:
        print(f"\n--- Expanded collection from {source['name']} ---")
        records, skip_reasons = collect_targeted(source["name"], source)
        # Deduplicate against existing pool
        new_records = [r for r in records if r.get("content_hash", "") not in existing_ids]
        print(f"  New unique records: {len(new_records)} / {len(records)} collected")
        all_new_records.extend(new_records)
        total_skipped += skip_reasons

    # ── Collect from new sources ──
    for source in NEW_SOURCES:
        print(f"\n--- New source: {source['source_name']} ---")
        records = add_new_source(source)
        new_records = [r for r in records if r.get("content_hash", "") not in existing_ids]
        print(f"  New unique records: {len(new_records)} / {len(records)} collected")
        all_new_records.extend(new_records)

    print(f"\n{'='*60}")
    print(f"Total new unique records collected: {len(all_new_records)}")

    if len(all_new_records) == 0:
        print("WARNING: No new records collected. Dataset construction will proceed with existing pool.")
        return 0

    # ── Save expansion records ──
    expansion_path = os.path.join(DATA_DIR, "expansion_records.jsonl")
    with open(expansion_path, "w") as f:
        for r in all_new_records:
            f.write(json.dumps(r) + "\n")
    print(f"Saved {len(all_new_records)} expansion records to {expansion_path}")

    # Classify new records
    print("\n--- Quick classification of new records ---")
    # Import classifier functions
    sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))
    try:
        from classify import classify_category, classify_difficulty, derive_root_cause, extract_tools
    except ImportError:
        # Inline minimal classifier
        print("  Using inline fallback classifier")

        def classify_category(text):
            from collections import Counter as Ct

            CAT_PATTERNS = {
                "api_integration": [r"\b(api|endpoint|oauth|token|auth|rate.limit|timeout)\b", r"\bcurl\b", r"\b(json|rest|graphql)\b"],
                "tool_misuse": [r"\b(wrong|incorrect|misuse|mistake|accident)\b", r"\b(parameter|argument|flag|command)\b"],
                "context_mismanagement": [r"\b(context|state|memory|leak|overflow|shared)\b", r"\b(session|connection).*(expir|timeout|drop)\b"],
                "configuration_errors": [r"\b(config|setting|environment|path|permission|dockerfile|yaml|yml|nginx)\b"],
                "error_handling": [r"\b(error|exception|crash|fail|unhandled|try|catch|except|traceback)\b"],
                "dependency_issues": [r"\b(dependenc|version|pip|npm|import|package|install|module)\b"],
                "data_processing": [r"\b(data|format|encod|pars|json|xml|csv|schema|datetime)\b"],
                "security_auth": [r"\b(security|auth|password|token|permission|injection|ssl|encrypt)\b"],
                "performance_hallucination": [r"\b(performance|slow|memory|latency|bottleneck|oom|timeout|hang)\b"],
                "workflow_orchestration": [r"\b(workflow|pipeline|orchestrat|ci.cd|deploy|sequence|parallel|concurrent|race)\b"],
            }
            scores = {}
            for cat, patterns in CAT_PATTERNS.items():
                score = sum(len(re.findall(p, text, re.IGNORECASE)) * (3 if i < 2 else 1) for i, p in enumerate(patterns))
                if score > 0:
                    scores[cat] = score
            return max(scores, key=scores.get) if scores else "error_handling"

        def classify_difficulty(text):
            length = len(text)
            code_blocks = len(re.findall(r"```[\s\S]*?```", text))
            tech_terms = len(re.findall(r"\b(error|exception|config|version|function|class|method|database|server|deploy|build|compile|runtime)\b", text.lower()))
            score = 0
            if length > 800: score += 8
            elif length < 100: score -= 3
            if code_blocks > 0: score += 4
            if tech_terms > 8: score += 6
            elif tech_terms > 3: score += 2
            if score >= 14: return "hard"
            elif score >= 5: return "medium"
            return "easy"

        def derive_root_cause(text):
            text_lower = text.lower()
            pats = [
                (r"\brate.?limit\b", "API rate limit exceeded during request processing"),
                (r"\b(timeout|timed?out)\b", "Network or API timeout causing connection failure"),
                (r"\b(wrong|incorrect|misus).*(tool|command|function)\b", "Incorrect tool or command selection for the task"),
                (r"\b(typo|misspel|wrong).*(config|setting|param)\b", "Configuration typo or incorrect parameter value"),
                (r"\b(environment|env) var.*(miss|wrong|unset)\b", "Missing or undefined environment variable"),
                (r"\b(path|directory).*(not found|wrong|non.exist)\b", "Invalid or non-existent file path in configuration"),
                (r"\b(version|upgrade|downgrade).*(conflict|incompat|break)\b", "Version incompatibility after dependency upgrade"),
                (r"\b(module|package|lib).*(not found|miss|conflict)\b", "Missing or conflicting package dependency"),
                (r"\b(import|import).*error\b", "Module import error due to wrong installation or path"),
                (r"\b(context|state|memory).*(leak|loss|overflow|exhaust)\b", "Memory leak from unbounded cache or growth"),
                (r"\b(parallel|concurrent|async).*(issue|state|conflict|race)\b", "Concurrent access conflict in parallel execution"),
                (r"\b(deadlock|circular wait)\b", "Deadlock from circular lock dependency"),
                (r"\b(sql|injection|inject).*(vulnerab|attack)\b", "Code injection vulnerability from unsanitized input"),
                (r"\b(password|secret|credential|key).*(plaintext|stor|leak|expos)\b", "Plaintext secrets exposed in code or config"),
                (r"\b(cors|csrf).*(error|block|misconfig)\b", "CORS/CSRF misconfiguration blocking legitimate requests"),
                (r"\b(performance|slow).*(issue|problem|degrad|query)\b", "Performance degradation from inefficient query or algorithm"),
                (r"\b(oom|out of memory)\b", "Out-of-memory error from loading oversized data"),
                (r"\b(pipeline|workflow|stage|ci.cd).*(order|sequence|fail)\b", "CI/CD pipeline stage ordering or dependency error"),
                (r"\b(airflow|dag|task).*(fail|error|schedule)\b", "Airflow DAG scheduling or dependency sequencing error"),
                (r"\b(mutable default|default argument).*(share|state)\b", "Mutable default argument causing state sharing across calls"),
            ]
            best, best_cnt = None, 0
            for pat, cause in pats:
                cnt = len(re.findall(pat, text_lower))
                if cnt > best_cnt:
                    best_cnt = cnt
                    best = cause
            return best or "Unknown root cause in agent failure scenario"

        def extract_tools(text):
            text_lower = text.lower()
            tools = set()
            tool_pats = [
                (r"\b(pip|pip3)\b", "pip_install"), (r"\b(npm)\b", "npm_install"),
                (r"\b(docker|dockerfile|container)\b", "docker"),
                (r"\b(docker-compose)\b", "docker_compose"),
                (r"\b(kubectl|kubernetes|k8s)\b", "kubectl"),
                (r"\b(git|github)\b", "git_operations"),
                (r"\b(ssh|scp|rsync)\b", "ssh"),
                (r"\b(curl|wget)\b", "curl"),
                (r"\b(api|endpoint|webhook)\b", "api_request"),
                (r"\b(python|python3)\b", "python"),
                (r"\b(bash|shell|terminal)\b", "shell_command"),
                (r"\b(pandas|DataFrame|numpy)\b", "pandas"),
                (r"\b(sql|database|postgres|mysql|sqlite|mongo)\b", "database_query"),
                (r"\b(aws|s3|ec2|lambda)\b", "aws_cli"),
                (r"\b(gcp|gcloud)\b", "gcloud_cli"),
                (r"\b(terraform)\b", "terraform"),
                (r"\b(nginx|apache)\b", "web_server_config"),
                (r"\b(ssl|tls|openssl)\b", "openssl"),
                (r"\b(jwt|oauth|token)\b", "jwt"),
                (r"\b(airflow|dag)\b", "airflow"),
                (r"\b(jenkins|circleci|github.actions)\b", "ci_cd"),
            ]
            for pat, tool in tool_pats:
                if re.search(pat, text_lower):
                    tools.add(tool)
            return sorted(list(tools))[:8] if tools else ["python"]

    new_category_dist = Counter()
    for i, r in enumerate(all_new_records):
        text = r.get("user_query", "")
        r["category"] = classify_category(text)
        r["difficulty"] = classify_difficulty(text)
        r["root_cause"] = derive_root_cause(text)
        r["tools"] = extract_tools(text)
        r["expected_tools"] = r["tools"]
        r["evaluation_criteria"] = []
        r["success_conditions"] = []
        new_category_dist[r["category"]] += 1

    print(f"\n  New records by category: {dict(new_category_dist.most_common())}")

    # ── Save classified expansion ──
    classified_expansion_path = os.path.join(DATA_DIR, "expansion_classified.jsonl")
    with open(classified_expansion_path, "w") as f:
        for r in all_new_records:
            f.write(json.dumps(r) + "\n")
    print(f"Saved {len(all_new_records)} classified expansion records to {classified_expansion_path}")

    return len(all_new_records)


if __name__ == "__main__":
    count = main()
    if count > 0:
        print(f"\n✅ Expansion collected {count} new records")
    else:
        print(f"\n⚠️ No new records collected")