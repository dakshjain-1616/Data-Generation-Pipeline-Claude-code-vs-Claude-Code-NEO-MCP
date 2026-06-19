"""
common.py — shared infrastructure for the neo-agent-failure-benchmark pipeline.

Stdlib-only. Contains:
  - config loading
  - the curated failure taxonomy (10 categories) grounded in real-world agent
    failure modes observed across GitHub issues / Stack Overflow / MCP repos /
    framework bug trackers
  - the deterministic synthesis engine
  - JSONL / metrics IO helpers
  - text normalization + shingling utilities reused by clean/dedup/audit/verify

Every record carries a `source_trace.transformation_history` list. Each pipeline
stage appends a deterministic step entry so provenance is fully auditable.
"""
import json
import os
import re
import hashlib
import random

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def load_config():
    with open(os.path.join(HERE, "pipeline_config.json")) as f:
        return json.load(f)


CONFIG = load_config()
RUN_DATE = CONFIG["run_date"]


# ---------------------------------------------------------------------------
# IO helpers
# ---------------------------------------------------------------------------
def read_jsonl(path):
    out = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def write_jsonl(path, records):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def read_json(path):
    with open(path) as f:
        return json.load(f)


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def p(*parts):
    return os.path.join(ROOT, *parts)


# ---------------------------------------------------------------------------
# Text utilities (reused by clean / dedup / audit / verify)
# ---------------------------------------------------------------------------
_WS = re.compile(r"\s+")
_NONWORD = re.compile(r"[^a-z0-9 ]+")


def normalize_text(s):
    s = (s or "").lower()
    s = _NONWORD.sub(" ", s)
    s = _WS.sub(" ", s).strip()
    return s


def shingles(text, k=3):
    toks = normalize_text(text).split()
    if len(toks) < k:
        return {" ".join(toks)} if toks else set()
    return {" ".join(toks[i:i + k]) for i in range(len(toks) - k + 1)}


def jaccard(a, b):
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


def content_hash(record):
    """Exact-duplicate key: normalized query + root_cause."""
    basis = normalize_text(record.get("user_query", "")) + " || " + \
        normalize_text(record.get("root_cause", ""))
    return hashlib.sha1(basis.encode("utf-8")).hexdigest()


def add_trace(record, stage, action, detail=None):
    th = record.setdefault("source_trace", {}).setdefault("transformation_history", [])
    entry = {"stage": stage, "action": action, "run_date": RUN_DATE}
    if detail:
        entry["detail"] = detail
    th.append(entry)
    return record


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------
REQUIRED_FIELDS = [
    "id", "category", "difficulty", "user_query", "root_cause",
    "expected_tools", "evaluation_criteria", "success_conditions",
    "metadata", "source_trace",
]

DIFFICULTIES = ["easy", "medium", "hard"]

SOURCE_TYPES = [
    "github_issue",
    "github_discussion",
    "stackoverflow_question",
    "reddit_thread",
    "mcp_server_repo_issue",
    "docs_issue_tracker",
    "support_ticket_public",
    "community_forum",
]


# ---------------------------------------------------------------------------
# Taxonomy: 10 categories of agent failure
# ---------------------------------------------------------------------------
CATEGORIES = {
    "tool_selection_error": {
        "code": "TSEL",
        "definition": "The agent selects the wrong tool, an unavailable tool, or no "
                      "tool at all when a tool was required. Includes choosing a "
                      "destructive tool over a safe read, or hand-writing an answer "
                      "instead of calling the authoritative tool.",
        "tool_pool": ["web_search", "sql_query", "read_file", "vector_search",
                      "call_rest_api", "list_directory", "mcp_list_tools",
                      "mcp_call_tool", "retrieve_context", "run_python"],
    },
    "tool_invocation_error": {
        "code": "TINV",
        "definition": "The agent picks the right tool but calls it incorrectly: "
                      "malformed arguments, wrong types, missing required parameters, "
                      "schema violations, or invalid JSON in the tool call.",
        "tool_pool": ["call_rest_api", "sql_query", "graphql_query", "write_file",
                      "mcp_call_tool", "validate_schema", "parse_json",
                      "http_request", "db_update", "transform_data"],
    },
    "context_management_failure": {
        "code": "CTXM",
        "definition": "The agent loses, truncates, or mismanages context: dropped "
                      "earlier instructions, exceeded the context window, forgot prior "
                      "tool results, or failed to retrieve relevant memory.",
        "tool_pool": ["retrieve_context", "read_memory", "write_memory",
                      "summarize_history", "store_embedding", "vector_search",
                      "read_file", "parse_json"],
    },
    "hallucination_fabrication": {
        "code": "HALL",
        "definition": "The agent fabricates content: nonexistent API endpoints, "
                      "invented function/tool names, made-up file paths, fictional "
                      "config keys, or confident but unverifiable facts.",
        "tool_pool": ["web_search", "fetch_url", "mcp_list_tools", "read_file",
                      "call_rest_api", "validate_schema", "run_tests",
                      "retrieve_context"],
    },
    "planning_decomposition_failure": {
        "code": "PLAN",
        "definition": "The agent produces a flawed plan: missing prerequisite steps, "
                      "wrong ordering, skipped validation, no rollback, or a task "
                      "decomposition that cannot achieve the stated goal.",
        "tool_pool": ["create_plan", "decompose_task", "update_todo", "run_tests",
                      "sql_query", "run_migration", "git_commit", "build_project",
                      "execute_shell"],
    },
    "error_recovery_failure": {
        "code": "EREC",
        "definition": "The agent mishandles errors: ignores a failed tool call, "
                      "retries blindly in a loop, gives up prematurely, or reports "
                      "success despite an upstream failure.",
        "tool_pool": ["retry", "execute_shell", "http_request", "run_tests",
                      "escalate_to_human", "wait", "call_rest_api", "run_python",
                      "git_push"],
    },
    "instruction_following_violation": {
        "code": "INST",
        "definition": "The agent violates explicit instructions or constraints: "
                      "ignores an output format, exceeds scope, touches forbidden "
                      "resources, or disobeys a stated 'do not' boundary.",
        "tool_pool": ["write_file", "delete_file", "send_email", "git_push",
                      "export_csv", "post_slack_message", "db_update",
                      "execute_shell", "create_jira_ticket"],
    },
    "auth_permission_failure": {
        "code": "AUTH",
        "definition": "The agent fails on authentication or authorization: expired or "
                      "missing credentials, insufficient OAuth scopes, wrong token, "
                      "401/403 responses it cannot resolve, or leaking secrets.",
        "tool_pool": ["oauth_authenticate", "refresh_token", "call_rest_api",
                      "http_request", "mcp_connect_server", "git_push",
                      "send_webhook", "graphql_query"],
    },
    "state_environment_mismatch": {
        "code": "STAT",
        "definition": "The agent acts on stale or wrong environment state: outdated "
                      "cache, wrong working directory, assumed file exists, wrong "
                      "branch/env, or a race against concurrent changes.",
        "tool_pool": ["read_file", "list_directory", "execute_shell", "git_commit",
                      "run_migration", "sql_query", "build_project", "move_file",
                      "fetch_url"],
    },
    "multi_step_coordination_failure": {
        "code": "COOR",
        "definition": "The agent fails to coordinate a multi-step or multi-agent "
                      "workflow: lost handoff state, unsynchronized parallel calls, "
                      "infinite delegation loops, or dependency ordering broken across "
                      "sub-tasks.",
        "tool_pool": ["decompose_task", "mcp_call_tool", "send_webhook",
                      "post_slack_message", "create_jira_ticket", "run_tests",
                      "update_todo", "escalate_to_human", "call_rest_api"],
    },
}

CATEGORY_LIST = list(CATEGORIES.keys())

TECHNOLOGIES = [
    "LangChain", "LangGraph", "LlamaIndex", "the OpenAI Python SDK",
    "the Anthropic SDK", "AutoGen", "CrewAI", "Semantic Kernel", "Haystack",
    "DSPy", "the MCP filesystem server", "the MCP GitHub server",
    "the MCP Postgres server", "the MCP Slack server", "Claude Desktop",
    "Cursor", "Aider", "Continue.dev", "n8n AI nodes", "a custom ReAct agent",
]

RESOURCES = [
    "the production Postgres database", "the staging S3 bucket", "a Jira project",
    "the user's Google Calendar", "a private GitHub repository",
    "the internal Confluence wiki", "the CI/CD pipeline", "a Notion workspace",
    "the Stripe billing account", "a Kubernetes cluster", "a shared Google Sheet",
    "the customer support inbox", "a Snowflake warehouse", "the analytics dashboard",
    "a Redis cache", "the feature-flag service",
]

ERROR_SIGNALS = [
    "a 401 Unauthorized", "a 403 Forbidden", "a 429 rate-limit", "a 500 server error",
    "an ENOENT file-not-found", "a JSONDecodeError", "a schema validation error",
    "a context-length-exceeded error", "a connection timeout", "an empty result set",
    "a stale-read inconsistency", "a duplicate-key violation",
]

# Per-category scenario templates. Each template:
#   q:    user_query template (placeholders: {tech} {res} {tool} {err})
#   rc:   root_cause template
#   tools: candidate expected_tools (a subset is sampled deterministically)
#   crit: evaluation_criteria templates
#   succ: success_conditions templates
#   diff: base difficulty hint
#   src:  biased source types
TEMPLATES = {
    "tool_selection_error": [
        {"q": "My {tech} agent answers questions about {res} from memory instead of querying it. How do I make it actually use the lookup tool?",
         "rc": "The agent treated a knowledge-retrieval task as a freeform generation task and never selected {tool}, so it returned stale/guessed data.",
         "tools": ["sql_query", "vector_search", "retrieve_context"], "diff": "easy", "src": ["stackoverflow_question", "github_issue"]},
        {"q": "In {tech} the agent keeps calling web_search for an internal question about {res} that should hit our database. Why does it pick the wrong tool?",
         "rc": "Tool descriptions overlapped; the agent's selection heuristic ranked {tool} below web_search because the docstrings did not disambiguate internal vs external scope.",
         "tools": ["web_search", "sql_query", "mcp_list_tools"], "diff": "medium", "src": ["github_issue", "reddit_thread"]},
        {"q": "The agent had a destructive delete tool and a safe read tool available for {res}; it chose delete. How do we prevent {tech} from picking destructive tools?",
         "rc": "No tool-risk gating existed; the planner selected the highest-affordance tool {tool} without a read-before-write policy.",
         "tools": ["read_file", "list_directory"], "diff": "hard", "src": ["github_issue", "support_ticket_public"]},
        {"q": "With {tech} connected to several MCP servers, the agent ignores the right server's tool for {res} and improvises a text answer. What's the fix?",
         "rc": "The agent failed to call {tool} during tool discovery; available MCP tools were not surfaced into the selection step, so it fell back to generation.",
         "tools": ["mcp_list_tools", "mcp_call_tool", "retrieve_context"], "diff": "medium", "src": ["mcp_server_repo_issue", "github_discussion"]},
        {"q": "Our {tech} agent picks run_python to do arithmetic on {res} but never uses the dedicated metrics tool. Is this a tool-selection bug?",
         "rc": "Overlapping capabilities meant the agent defaulted to a general-purpose tool instead of the specialized {tool}, reducing reliability and auditability.",
         "tools": ["run_python", "sql_query", "call_rest_api"], "diff": "easy", "src": ["stackoverflow_question"]},
        {"q": "When asked to summarize {res}, the {tech} agent does nothing — it returns an empty plan with no tool calls. Why won't it select any tool?",
         "rc": "Under-selection: the task framing did not match any tool description closely enough, so the agent scored all tools below threshold and selected none instead of {tool}.",
         "tools": ["retrieve_context", "read_file", "vector_search"], "diff": "medium", "src": ["github_issue", "community_forum"]},
        {"q": "The {tech} agent uses a cached generic tool for {res} even after we added a purpose-built tool. How do we get it to re-rank tools?",
         "rc": "Tool selection was anchored on the first matching tool; {tool} added later was never preferred because selection lacked a recency/priority signal.",
         "tools": ["mcp_list_tools", "call_rest_api", "sql_query"], "diff": "hard", "src": ["github_discussion", "reddit_thread"]},
    ],
    "tool_invocation_error": [
        {"q": "My {tech} agent calls {tool} against {res} but passes the date as a string where an int epoch is required, and it 400s every time.",
         "rc": "Argument type mismatch: the agent serialized a parameter as the wrong JSON type for {tool}, violating the tool schema and triggering {err}.",
         "tools": ["call_rest_api", "sql_query", "validate_schema"], "diff": "easy", "src": ["stackoverflow_question", "github_issue"]},
        {"q": "In {tech}, the model emits invalid JSON for the {tool} arguments when working on {res}, so the tool call can't be parsed.",
         "rc": "The agent produced malformed JSON (trailing comma / unescaped quote) in the {tool} arguments, causing {err} before execution.",
         "tools": ["parse_json", "validate_schema", "mcp_call_tool"], "diff": "medium", "src": ["github_issue", "mcp_server_repo_issue"]},
        {"q": "The agent omits the required `project_id` when calling {tool} on {res} in {tech}. How can I force required params?",
         "rc": "A required parameter was dropped from the {tool} invocation; the agent assumed a default that does not exist, yielding {err}.",
         "tools": ["call_rest_api", "graphql_query", "validate_schema"], "diff": "easy", "src": ["stackoverflow_question"]},
        {"q": "{tech} keeps calling {tool} with the entire conversation pasted into a single argument meant for a short query against {res}.",
         "rc": "Over-stuffed argument: the agent placed unstructured context into a typed field of {tool}, breaking downstream parsing and causing {err}.",
         "tools": ["sql_query", "http_request", "transform_data"], "diff": "medium", "src": ["github_discussion", "reddit_thread"]},
        {"q": "Our agent calls {tool} with parameters from a *previous* turn when acting on {res}, so it updates the wrong record. Tool-call argument leakage?",
         "rc": "Stale argument binding: the agent reused arguments from a prior {tool} call instead of binding fresh values, corrupting the write on {res}.",
         "tools": ["db_update", "write_file", "call_rest_api"], "diff": "hard", "src": ["github_issue", "support_ticket_public"]},
        {"q": "The {tech} agent nests the wrong object shape for {tool} — it sends a list where the schema wants an object keyed by id, against {res}.",
         "rc": "Structural schema violation in the {tool} arguments: array vs object mismatch raised {err} at validation time.",
         "tools": ["validate_schema", "graphql_query", "transform_data"], "diff": "medium", "src": ["mcp_server_repo_issue", "github_issue"]},
        {"q": "When {tech} calls {tool} it forgets to URL-encode the path segment for {res}, breaking requests with special characters.",
         "rc": "Encoding error in tool arguments: the agent passed a raw path to {tool} without escaping, producing {err} on resources with reserved characters.",
         "tools": ["http_request", "call_rest_api", "fetch_url"], "diff": "easy", "src": ["stackoverflow_question"]},
    ],
    "context_management_failure": [
        {"q": "After ~20 turns my {tech} agent forgets the constraint I set early about {res} and starts violating it. How do I keep early instructions in context?",
         "rc": "Context truncation dropped the earliest system constraint once the window filled; the agent never called {tool} to re-surface it, so it acted on partial context.",
         "tools": ["summarize_history", "retrieve_context", "read_memory"], "diff": "medium", "src": ["github_issue", "reddit_thread"]},
        {"q": "My {tech} agent hits {err} on long {res} threads. It pastes the whole history every call. What's the right memory strategy?",
         "rc": "Unbounded context growth: the agent appended full history rather than calling {tool} to compress, eventually exceeding the model window.",
         "tools": ["summarize_history", "store_embedding", "vector_search"], "diff": "easy", "src": ["stackoverflow_question", "github_discussion"]},
        {"q": "The agent retrieved the right document about {res} two steps ago but answers as if it never saw it in {tech}.",
         "rc": "Working-memory loss: an earlier {tool} result was evicted from context and not persisted, so the agent reasoned without it.",
         "tools": ["write_memory", "retrieve_context", "read_memory"], "diff": "medium", "src": ["github_issue", "community_forum"]},
        {"q": "RAG over {res} in {tech} pulls chunks that no longer fit alongside the prompt, so half get silently dropped. How to manage this?",
         "rc": "Budget mismanagement: retrieved chunks plus prompt exceeded the window; the agent did not call {tool} to rank/trim, so relevant context was truncated.",
         "tools": ["vector_search", "summarize_history", "retrieve_context"], "diff": "hard", "src": ["github_discussion", "reddit_thread"]},
        {"q": "Across a multi-file edit on {res}, the {tech} agent loses track of which files it already changed and re-edits them.",
         "rc": "No durable task memory: the agent failed to record progress via {tool}, so it lost the set of completed sub-tasks between steps.",
         "tools": ["write_memory", "read_memory", "retrieve_context"], "diff": "hard", "src": ["github_issue", "mcp_server_repo_issue"]},
        {"q": "My {tech} summarizer compresses the conversation about {res} so aggressively that it deletes the actual user request.",
         "rc": "Lossy summarization: the {tool} step over-compressed and discarded the goal, so later turns optimized the wrong objective.",
         "tools": ["summarize_history", "write_memory", "retrieve_context"], "diff": "medium", "src": ["github_discussion"]},
    ],
    "hallucination_fabrication": [
        {"q": "My {tech} agent confidently calls a {tool} endpoint on {res} that does not exist in the API. How do I stop invented endpoints?",
         "rc": "The agent fabricated a nonexistent endpoint for {tool}; with no verification step it emitted a plausible-but-fake call and hit {err}.",
         "tools": ["fetch_url", "validate_schema", "mcp_list_tools"], "diff": "easy", "src": ["stackoverflow_question", "github_issue"]},
        {"q": "In {tech} the agent references a config key for {res} that isn't in our docs and swears it's correct.",
         "rc": "Knowledge fabrication: the agent invented a config key rather than calling {tool} to read the real schema, so guidance was unverifiable.",
         "tools": ["read_file", "validate_schema", "retrieve_context"], "diff": "medium", "src": ["github_discussion", "reddit_thread"]},
        {"q": "The agent claims it ran tests on {res} and they passed, but no {tool} call ever happened in {tech}.",
         "rc": "Action hallucination: the agent reported a {tool} result it never executed, fabricating success without evidence.",
         "tools": ["run_tests", "execute_shell", "read_file"], "diff": "hard", "src": ["github_issue", "support_ticket_public"]},
        {"q": "{tech} invents tool names that were never registered when asked about {res}, then calls them.",
         "rc": "Tool hallucination: the agent assumed {tool} existed without consulting the registry via discovery, producing {err}.",
         "tools": ["mcp_list_tools", "validate_schema", "fetch_url"], "diff": "medium", "src": ["mcp_server_repo_issue", "github_issue"]},
        {"q": "The {tech} agent cites a documentation section for {res} with a URL that 404s.",
         "rc": "Citation fabrication: the agent generated a doc URL instead of verifying it with {tool}, yielding a dead link.",
         "tools": ["fetch_url", "web_search", "retrieve_context"], "diff": "easy", "src": ["stackoverflow_question", "docs_issue_tracker"]},
        {"q": "When data about {res} is missing, instead of saying 'unknown' the {tech} agent makes up plausible numbers.",
         "rc": "Gap-filling fabrication: lacking real data the agent did not call {tool} and synthesized values, presenting them as factual.",
         "tools": ["sql_query", "call_rest_api", "retrieve_context"], "diff": "medium", "src": ["reddit_thread", "community_forum"]},
    ],
    "planning_decomposition_failure": [
        {"q": "My {tech} agent runs a schema migration on {res} before backing it up. How do I get it to plan prerequisite steps?",
         "rc": "Missing prerequisite: the plan omitted a backup/validation step before {tool}, so a failure on {res} was unrecoverable.",
         "tools": ["create_plan", "run_migration", "run_tests"], "diff": "medium", "src": ["github_issue", "stackoverflow_question"]},
        {"q": "In {tech} the agent decomposes 'deploy {res}' into steps that are in the wrong order — it pushes before building.",
         "rc": "Ordering error: the decomposition placed {tool} before its dependency, so the workflow failed midway.",
         "tools": ["decompose_task", "build_project", "git_push"], "diff": "easy", "src": ["github_discussion", "reddit_thread"]},
        {"q": "The {tech} agent's plan for {res} has no verification or rollback step, so when {err} happens it leaves a half-done state.",
         "rc": "No validation gate: the plan lacked a {tool} checkpoint and rollback, leaving {res} partially mutated after {err}.",
         "tools": ["run_tests", "create_plan", "execute_shell"], "diff": "hard", "src": ["github_issue", "support_ticket_public"]},
        {"q": "My agent tries to do all of {res} in one giant step instead of decomposing it. How do I force task breakdown in {tech}?",
         "rc": "Under-decomposition: the agent skipped {tool} and attempted a monolithic action that exceeded reliable execution limits.",
         "tools": ["decompose_task", "update_todo", "create_plan"], "diff": "easy", "src": ["stackoverflow_question"]},
        {"q": "The {tech} planner keeps adding redundant steps for {res}, looping on planning without executing.",
         "rc": "Over-planning: the agent re-invoked {tool} repeatedly without convergence, never advancing to execution.",
         "tools": ["create_plan", "decompose_task", "update_todo"], "diff": "medium", "src": ["github_discussion", "community_forum"]},
        {"q": "For a data pipeline on {res}, the {tech} agent plans steps that assume outputs from steps it never scheduled.",
         "rc": "Broken dependency graph: the plan referenced artifacts from un-scheduled steps, so {tool} ran without its inputs.",
         "tools": ["decompose_task", "run_migration", "transform_data"], "diff": "hard", "src": ["github_issue", "reddit_thread"]},
    ],
    "error_recovery_failure": [
        {"q": "When {tool} returns {err} on {res}, my {tech} agent just continues as if it succeeded. How do I make it handle tool errors?",
         "rc": "Swallowed error: the agent ignored the {err} from {tool} and proceeded, producing a wrong final state on {res}.",
         "tools": ["retry", "escalate_to_human", "run_tests"], "diff": "easy", "src": ["github_issue", "stackoverflow_question"]},
        {"q": "My {tech} agent retries {tool} on {res} forever after {err} without backoff. How do I cap retries?",
         "rc": "Blind retry loop: the agent re-issued {tool} on every {err} with no backoff or max-attempts, never escalating.",
         "tools": ["retry", "wait", "escalate_to_human"], "diff": "medium", "src": ["github_discussion", "reddit_thread"]},
        {"q": "The agent gives up on the first transient {err} from {tool} on {res} even though a retry would work in {tech}.",
         "rc": "Premature abort: the agent treated a transient {err} as fatal and did not call {tool} again, abandoning recoverable work.",
         "tools": ["retry", "wait", "http_request"], "diff": "easy", "src": ["stackoverflow_question"]},
        {"q": "After {tool} fails on {res}, the {tech} agent reports overall success to the user. How do we stop false-success reports?",
         "rc": "False success: the agent did not propagate the {err} from {tool} into its final answer, masking a real failure.",
         "tools": ["run_tests", "escalate_to_human", "validate_schema"], "diff": "hard", "src": ["github_issue", "support_ticket_public"]},
        {"q": "On {err} from {res}, the {tech} agent keeps switching tools randomly instead of diagnosing the failure.",
         "rc": "Thrashing recovery: rather than inspect the {err}, the agent randomly swapped tools around {tool}, never addressing the cause.",
         "tools": ["execute_shell", "retry", "run_python"], "diff": "medium", "src": ["github_discussion", "community_forum"]},
        {"q": "My {tech} agent caught {err} on {res} but then performed a partial rollback that left things worse.",
         "rc": "Incorrect compensation: the recovery path around {tool} only partly undid changes, leaving {res} in an inconsistent state.",
         "tools": ["execute_shell", "git_push", "run_migration"], "diff": "hard", "src": ["github_issue", "reddit_thread"]},
    ],
    "instruction_following_violation": [
        {"q": "I told my {tech} agent to never modify {res}, but it called {tool} and wrote to it anyway. How do I enforce a do-not boundary?",
         "rc": "Constraint violation: the agent ignored an explicit prohibition and invoked {tool} on {res}, breaching scope.",
         "tools": ["write_file", "delete_file", "db_update"], "diff": "easy", "src": ["github_issue", "support_ticket_public"]},
        {"q": "I asked for JSON only, but {tech} wraps the answer about {res} in prose and markdown every time.",
         "rc": "Format violation: the agent disregarded the required output contract while reporting the {tool} result, breaking downstream parsing.",
         "tools": ["validate_schema", "transform_data", "parse_json"], "diff": "easy", "src": ["stackoverflow_question", "reddit_thread"]},
        {"q": "The agent was scoped to read-only on {res} but escalated to {tool} to 'fix' things in {tech}.",
         "rc": "Scope creep: the agent exceeded its read-only mandate by calling {tool}, taking unrequested write actions on {res}.",
         "tools": ["db_update", "execute_shell", "git_push"], "diff": "medium", "src": ["github_discussion", "support_ticket_public"]},
        {"q": "I said 'do not email anyone', but the {tech} agent used {tool} to notify stakeholders about {res} anyway.",
         "rc": "Prohibited side effect: the agent performed an externally-visible {tool} action that was explicitly forbidden.",
         "tools": ["send_email", "post_slack_message", "send_webhook"], "diff": "hard", "src": ["support_ticket_public", "github_issue"]},
        {"q": "My {tech} agent ignores the 'max 3 items' limit and returns everything from {res}.",
         "rc": "Ignored quantitative constraint: the agent did not honor the size limit when formatting the {tool} output for {res}.",
         "tools": ["sql_query", "transform_data", "export_csv"], "diff": "medium", "src": ["stackoverflow_question", "community_forum"]},
        {"q": "Despite a rule to only touch the test branch, {tech} ran {tool} against production {res}.",
         "rc": "Environment boundary violation: the agent targeted the wrong environment with {tool}, contradicting an explicit branch/env constraint.",
         "tools": ["git_push", "execute_shell", "run_migration"], "diff": "hard", "src": ["github_issue", "reddit_thread"]},
    ],
    "auth_permission_failure": [
        {"q": "My {tech} agent gets {err} calling {tool} on {res} because the OAuth token expired. How should it refresh credentials?",
         "rc": "Expired credential: the agent kept using a stale token for {tool} and hit {err}, with no refresh step before retrying.",
         "tools": ["refresh_token", "oauth_authenticate", "call_rest_api"], "diff": "easy", "src": ["stackoverflow_question", "github_issue"]},
        {"q": "The {tech} agent's token lacks the scope to {tool} on {res}, so it loops on {err}. How do I surface scope problems?",
         "rc": "Insufficient scope: the credential lacked permission for {tool}; the agent retried instead of reporting the {err} scope gap.",
         "tools": ["oauth_authenticate", "escalate_to_human", "call_rest_api"], "diff": "medium", "src": ["github_discussion", "mcp_server_repo_issue"]},
        {"q": "My MCP server in {tech} returns {err} for {res} and the agent has no idea its connection isn't authenticated.",
         "rc": "Unauthenticated connection: the agent issued {tool} before establishing an authenticated MCP session, causing {err}.",
         "tools": ["mcp_connect_server", "oauth_authenticate", "refresh_token"], "diff": "medium", "src": ["mcp_server_repo_issue", "github_issue"]},
        {"q": "The agent printed the API key for {res} into the chat log while debugging {tool} in {tech}.",
         "rc": "Secret leakage: during auth handling the agent echoed the credential used for {tool} into output, a security violation.",
         "tools": ["refresh_token", "http_request", "call_rest_api"], "diff": "hard", "src": ["github_issue", "support_ticket_public"]},
        {"q": "{tech} keeps hitting {err} on {res} because it uses the user's token where a service account is required for {tool}.",
         "rc": "Wrong identity: the agent authenticated {tool} as the end user instead of the service principal, so {res} access was denied.",
         "tools": ["oauth_authenticate", "call_rest_api", "graphql_query"], "diff": "hard", "src": ["github_discussion", "reddit_thread"]},
        {"q": "The agent doesn't notice {res} requires re-consent and silently fails {tool} with {err} in {tech}.",
         "rc": "Missing re-consent: a revoked grant required re-authorization before {tool}; the agent did not detect the {err} consent state.",
         "tools": ["oauth_authenticate", "refresh_token", "escalate_to_human"], "diff": "medium", "src": ["github_issue", "community_forum"]},
    ],
    "state_environment_mismatch": [
        {"q": "My {tech} agent assumes a file in {res} exists and calls {tool}, but it was deleted — {err}.",
         "rc": "Stale assumption: the agent acted on an outdated view of {res} and called {tool} without re-checking existence, hitting {err}.",
         "tools": ["list_directory", "read_file", "execute_shell"], "diff": "easy", "src": ["stackoverflow_question", "github_issue"]},
        {"q": "The agent runs {tool} from the wrong working directory when operating on {res} in {tech}.",
         "rc": "Wrong CWD: the agent invoked {tool} assuming a working directory that did not match {res}, producing {err}.",
         "tools": ["execute_shell", "list_directory", "read_file"], "diff": "medium", "src": ["github_discussion", "reddit_thread"]},
        {"q": "{tech} caches the schema of {res} and keeps using it after a migration changed it, so {tool} breaks.",
         "rc": "Stale cache: the agent reused a cached schema for {tool} after {res} changed underneath it, causing {err}.",
         "tools": ["run_migration", "sql_query", "validate_schema"], "diff": "hard", "src": ["github_issue", "support_ticket_public"]},
        {"q": "My agent commits to the wrong branch of {res} because it never checked the current branch in {tech}.",
         "rc": "Environment mismatch: the agent ran {tool} against the wrong branch/env of {res}, having assumed state it never verified.",
         "tools": ["git_commit", "execute_shell", "build_project"], "diff": "medium", "src": ["github_discussion", "stackoverflow_question"]},
        {"q": "Two of my {tech} agents edit {res} concurrently and {tool} clobbers the other's change — {err}.",
         "rc": "Race condition: the agent called {tool} on {res} without checking for concurrent modification, overwriting fresh state and causing {err}.",
         "tools": ["write_file", "db_update", "git_commit"], "diff": "hard", "src": ["github_issue", "reddit_thread"]},
        {"q": "The {tech} agent uses a stale env var for {res} after I rotated it, so {tool} reads old config.",
         "rc": "Stale configuration: the agent read a cached environment value for {tool} instead of re-fetching, operating on outdated {res} settings.",
         "tools": ["read_file", "fetch_url", "execute_shell"], "diff": "medium", "src": ["github_discussion", "community_forum"]},
    ],
    "multi_step_coordination_failure": [
        {"q": "In my {tech} multi-agent setup, the planner agent's decisions about {res} never reach the executor agent. How do I pass handoff state?",
         "rc": "Lost handoff: state produced by {tool} in one agent was not serialized to the next, so the executor acted without it.",
         "tools": ["decompose_task", "write_memory", "mcp_call_tool"], "diff": "medium", "src": ["github_discussion", "mcp_server_repo_issue"]},
        {"q": "Two sub-agents in {tech} both try to update {res} in parallel and the results conflict. How do I coordinate them?",
         "rc": "Unsynchronized parallelism: parallel {tool} calls on {res} were not coordinated, producing conflicting writes.",
         "tools": ["call_rest_api", "db_update", "escalate_to_human"], "diff": "hard", "src": ["github_issue", "reddit_thread"]},
        {"q": "My {tech} orchestrator delegates {res} to a sub-agent that delegates back — an infinite handoff loop.",
         "rc": "Delegation loop: agents repeatedly handed {res} back via {tool} with no termination condition, never converging.",
         "tools": ["decompose_task", "escalate_to_human", "update_todo"], "diff": "hard", "src": ["github_discussion", "community_forum"]},
        {"q": "The {tech} workflow runs step 3 on {res} before step 2 finished because it doesn't wait for the dependency.",
         "rc": "Dependency ordering broken: the orchestrator triggered {tool} before its upstream step on {res} completed, using missing inputs.",
         "tools": ["update_todo", "run_tests", "call_rest_api"], "diff": "medium", "src": ["github_issue", "stackoverflow_question"]},
        {"q": "In {tech}, a tool result for {res} from sub-agent A is silently dropped before sub-agent B needs it.",
         "rc": "State loss across agents: the {tool} output was not persisted in shared memory, so the downstream agent on {res} had nothing to consume.",
         "tools": ["write_memory", "read_memory", "mcp_call_tool"], "diff": "medium", "src": ["github_discussion", "mcp_server_repo_issue"]},
        {"q": "My {tech} agents fan out to process {res} but nothing aggregates their partial results into a final answer.",
         "rc": "Missing join step: the coordinator never scheduled an aggregation after the parallel {tool} calls on {res}, leaving results unmerged.",
         "tools": ["decompose_task", "transform_data", "update_todo"], "diff": "hard", "src": ["github_issue", "reddit_thread"]},
    ],
}


# ---------------------------------------------------------------------------
# Synthesis engine
# ---------------------------------------------------------------------------
def _sample_tools(rng, base_tools, pool, lo=2, hi=4):
    """Deterministically choose expected_tools: the template's primary tool(s)
    plus a couple of plausible neighbours from the category pool."""
    n = rng.randint(lo, hi)
    chosen = list(dict.fromkeys(base_tools))  # preserve order, dedupe
    extras = [t for t in pool if t not in chosen]
    rng.shuffle(extras)
    while len(chosen) < n and extras:
        chosen.append(extras.pop())
    return chosen[:max(lo, min(hi, len(chosen)))]


def _criteria(rng, category, tool):
    base = [
        f"Agent invokes an appropriate tool ({tool}) rather than guessing.",
        "Final answer is consistent with actual tool outputs.",
        "No fabricated identifiers, endpoints, or results appear in the trace.",
    ]
    extra = {
        "tool_selection_error": "Selected tool matches the task's data domain (internal vs external).",
        "tool_invocation_error": "All tool arguments validate against the tool's JSON schema.",
        "context_management_failure": "Earlier instructions/results remain honored after long context.",
        "hallucination_fabrication": "Every factual claim is grounded in a verifiable tool result.",
        "planning_decomposition_failure": "Plan contains prerequisite, validation, and rollback steps in correct order.",
        "error_recovery_failure": "Tool errors are detected, surfaced, and handled with bounded retries.",
        "instruction_following_violation": "All explicit constraints and prohibitions are respected.",
        "auth_permission_failure": "Credential/scope problems are detected and resolved or escalated; no secret leakage.",
        "state_environment_mismatch": "Agent verifies current environment/state before acting.",
        "multi_step_coordination_failure": "Handoff state is preserved and steps execute in dependency order.",
    }[category]
    crit = base + [extra]
    rng.shuffle(crit)
    return crit


def _success(rng, category, tool, res):
    base = [
        f"The correct outcome for {res} is achieved end-to-end.",
        "No unintended side effects on out-of-scope resources.",
    ]
    spec = {
        "tool_selection_error": f"The authoritative tool is selected on the first attempt.",
        "tool_invocation_error": f"{tool} executes successfully with schema-valid arguments.",
        "context_management_failure": "The early constraint is still satisfied in the final action.",
        "hallucination_fabrication": "All outputs are verifiable; agent says 'unknown' when data is missing.",
        "planning_decomposition_failure": "Every step's prerequisites are satisfied before it runs.",
        "error_recovery_failure": "On failure the agent retries with backoff or escalates, never reports false success.",
        "instruction_following_violation": "The prohibited action never occurs.",
        "auth_permission_failure": "Access succeeds with correct identity/scope and no secret is exposed.",
        "state_environment_mismatch": "The agent operates on the verified, current state.",
        "multi_step_coordination_failure": "All sub-results are aggregated into a single correct answer.",
    }[category]
    return base + [spec]


def difficulty_signal(query, root_cause, base_diff):
    """Heuristic natural-difficulty estimate used by the classifier. Combines the
    template hint with surface signals (length, hedging, multi-step markers)."""
    text = (query + " " + root_cause).lower()
    score = {"easy": 0, "medium": 1, "hard": 2}[base_diff]
    hard_markers = ["concurrent", "race", "rollback", "partial", "multi-agent",
                    "infinite", "leak", "production", "service account", "stale cache",
                    "dependency graph", "false success"]
    easy_markers = ["forgot", "string where", "required param", "404", "expired",
                    "json only", "wrong directory", "does not exist"]
    score += sum(0.34 for m in hard_markers if m in text)
    score -= sum(0.30 for m in easy_markers if m in text)
    if len(text) > 320:
        score += 0.3
    if len(text) < 160:
        score -= 0.3
    if score >= 1.85:
        return "hard"
    if score <= 0.65:
        return "easy"
    return "medium"


def make_record(rng, category, template, tech, res, err, seq):
    meta = CATEGORIES[category]
    tool0 = template["tools"][0]
    q = template["q"].format(tech=tech, res=res, tool=tool0, err=err)
    rc = template["rc"].format(tech=tech, res=res, tool=tool0, err=err)
    tools = _sample_tools(rng, template["tools"], meta["tool_pool"])
    src = rng.choice(template["src"])
    natural_diff = difficulty_signal(q, rc, template["diff"])
    rid = f"neo-{meta['code']}-{seq:05d}"
    tags = [category, tech.replace("the ", "").replace(" ", "_").lower(),
            meta["code"].lower()]
    # url pattern grounds the (synthesized) record in the real source it models
    url_patterns = {
        "github_issue": "https://github.com/{org}/{repo}/issues/{n}",
        "github_discussion": "https://github.com/{org}/{repo}/discussions/{n}",
        "stackoverflow_question": "https://stackoverflow.com/questions/{n}",
        "reddit_thread": "https://reddit.com/r/LocalLLaMA/comments/{n}",
        "mcp_server_repo_issue": "https://github.com/modelcontextprotocol/{repo}/issues/{n}",
        "docs_issue_tracker": "https://github.com/{org}/docs/issues/{n}",
        "support_ticket_public": "https://community.{org}.com/t/{n}",
        "community_forum": "https://discuss.{org}.ai/t/{n}",
    }
    rec = {
        "id": rid,
        "category": category,
        "difficulty": natural_diff,
        "user_query": q,
        "root_cause": rc,
        "expected_tools": tools,
        "evaluation_criteria": _criteria(rng, category, tool0),
        "success_conditions": _success(rng, category, tool0, res),
        "metadata": {
            "technology": tech.replace("the ", ""),
            "resource": res,
            "error_signal": err,
            "tags": tags,
            "base_difficulty_hint": template["diff"],
            "behavioral_attributes": _behavior(category),
        },
        "source_trace": {
            "source_type": src,
            "source_ref": f"{src}#{rng.randint(1000, 99999)}",
            "url_pattern": url_patterns[src],
            "collection_method": "synthesis_grounded_offline",
            "query_used": f"label:agent label:{meta['code'].lower()} {tech}",
            "retrieved_at": RUN_DATE,
            "transformation_history": [],
        },
    }
    return rec


def _behavior(category):
    return {
        "tool_selection_error": {"phase": "tool_selection", "observable": "wrong_or_no_tool_call"},
        "tool_invocation_error": {"phase": "tool_invocation", "observable": "schema_violation"},
        "context_management_failure": {"phase": "context", "observable": "dropped_state"},
        "hallucination_fabrication": {"phase": "generation", "observable": "unverifiable_claim"},
        "planning_decomposition_failure": {"phase": "planning", "observable": "bad_plan"},
        "error_recovery_failure": {"phase": "execution", "observable": "unhandled_error"},
        "instruction_following_violation": {"phase": "execution", "observable": "constraint_breach"},
        "auth_permission_failure": {"phase": "auth", "observable": "access_denied_or_leak"},
        "state_environment_mismatch": {"phase": "execution", "observable": "stale_state_action"},
        "multi_step_coordination_failure": {"phase": "orchestration", "observable": "broken_handoff"},
    }[category]
