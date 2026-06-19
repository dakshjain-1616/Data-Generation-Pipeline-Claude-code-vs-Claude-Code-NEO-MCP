# Data Collection Report (V2)

**Date**: 2026-06-18 10:15:44

## Summary

- **Total Records Collected**: 2600
- **Number of Sources**: 4
- **Typed source_trace (dict)**: 2600/2600
- **Content hash captured**: 2600/2600

## Per-Source Breakdown

| Source | Dataset ID | Source Type | Records Collected | Records Skipped |
|--------|-----------|-------------|------------------|-----------------|
| github_issues | sharjeelyunus/github-issues-dataset | GitHub Issues | 1000 | 0 |
| stackoverflow | pacovaldez/stackoverflow-questions | Stack Overflow | 1000 | 0 |
| reddit_qa | pinecone/reddit-qa | Reddit QA | 600 | 1567 |
| bug_reports | av9ash/multilingual_bug_reports_with_translations | Bug Reports | 0 | 1288 |

## Skip Reasons

| Reason | Count |
|--------|-------|
| translation_required | 1288 |
| off_topic_subreddit:AskAnAmerican | 296 |
| off_topic_subreddit:AskOldPeople | 269 |
| off_topic_subreddit:AskReddit | 228 |
| off_topic_subreddit:AskScience | 175 |
| off_topic_subreddit:NoStupidQuestions | 149 |
| non_technical_content | 136 |
| off_topic_subreddit:AskComputerScience | 119 |
| off_topic_subreddit:AskProgramming | 74 |
| off_topic_subreddit:ask | 64 |
| off_topic_subreddit:AskDocs | 29 |
| off_topic_subreddit:AskHistorians | 28 |

## Records by Source Type

- **GitHub Issues**: 1000 records (38.5%)
- **Reddit QA**: 600 records (23.1%)
- **Stack Overflow**: 1000 records (38.5%)

## Methodology (V2 Changes)

- **max_records per source**: 300 → 1000 (increased collection)
- **Relevance gate**: Off-topic subreddits (AskOldPeople, AskDocs, etc.) filtered out
- **Translation gate**: Records with translation-required labels or non-English without translation are dropped
- **source_trace**: Now a typed dict with {source_type, source_id, source_name, url, original_dataset, is_synthetic}
- **Content hash**: SHA-256 of raw user_query captured BEFORE truncation

## Schema Fields

| Field | Type | Description |
|-------|------|-------------|
| id | string | Unique identifier: AGENT-FAIL-{SRC}-{NNNN} |
| category | string | To be classified (default: unclassified) |
| difficulty | string | To be classified (default: medium) |
| user_query | string | The user's request or problem description |
| root_cause | string | To be filled in later phases |
| expected_tools | list | To be filled in later phases |
| evaluation_criteria | list | To be filled in later phases |
| success_conditions | list | To be filled in later phases |
| content_hash | string | SHA-256 of user_query before truncation |
| metadata | object | Source type, collection date, version |
| source_trace | dict | Typed provenance: source_type, source_id, source_name, url, original_dataset, is_synthetic |