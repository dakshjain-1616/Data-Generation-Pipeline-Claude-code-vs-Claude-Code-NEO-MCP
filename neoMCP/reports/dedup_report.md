# Deduplication Report (V2)

**Date**: 2026-06-18 10:21:58

## Summary

- **Records Before**: 3185
- **Non-Technical Removed**: 26
- **Exact Duplicates Removed**: 376
- **Near-Duplicates Removed (threshold=0.85)**: 232
- **Total Removed**: 634 (19.91%)
- **Records After Deduplication**: 2551
- **Duplicate IDs**: 0 verified
- **Duplicate Queries**: 0 verified

## Methodology

### Content Relevance Gate
- Scans each record for non-technical patterns (personal advice, health, relationships, etc.)
- Requires at least 3 technical keyword matches to pass
- Short texts (<40 chars) with no technical keywords are rejected

### Exact Deduplication
- SHA-256 hash of normalized user_query
- First occurrence kept, subsequent duplicates removed

### Near-Duplicate Detection
- Model: sentence-transformers/all-MiniLM-L6-v2 (384-dim)
- Cosine similarity with threshold 0.85
- Greedy clustering: keep first, remove subsequent similar items

## Per-Source Impact

| Source Type | Before | After | Removed |
|------------|--------|-------|---------|
| Bug Reports | 131 | 130 | 1 |
| GitHub Issues | 1148 | 993 | 155 |
| Reddit QA | 746 | 432 | 314 |
| Stack Overflow | 1160 | 996 | 164 |

## Non-Technical Content Removed (samples)

- **AGENT-FAIL-0161**: Have you ever had to scold your kids as adults and rightfully so? — No kids, but
- **AGENT-FAIL-0347**: Is it worth it to work through rough patches in a marriage if you’re young? Do o
- **AGENT-FAIL-0426**: I’m still young, but this has been eating up my mind lately. In other subreddits
- **AGENT-FAIL-0676**: To those who struggled with anxiety young, how did you/your relationship with it
- **AGENT-FAIL-0813**: Hi everyone! So just recently, I got into the habit of devouring research papers
- **AGENT-FAIL-0987**: Is it worth it to work through rough patches in a marriage if you’re young? Do o
- **AGENT-FAIL-GIT-0180**: Unused assignment warning should trigger for structs — This code should ideally 
- **AGENT-FAIL-GIT-0331**: spec: Clarify semantics of interface to interface assignment — When assigning an
- **AGENT-FAIL-GIT-0640**: Add support for www.be-at.tv — example url (shortened): http://www.be-at.tv/i3wC
- **AGENT-FAIL-STA-0221**: Sorting an array of strings in C — I have an assignment I've been working on for

## Exact Duplicate Examples

| # | Kept ID | Removed ID | Preview |
|---|---------|------------|---------|
| 1 | AGENT-FAIL-0998 | AGENT-FAIL-GIT-0000 | Output file size with -s or -g — Was: http://bitbucket.org/r |
| 2 | AGENT-FAIL-0235 | AGENT-FAIL-GIT-0005 | Add debug representation of trait objects — ### Updated desc |
| 3 | AGENT-FAIL-0849 | AGENT-FAIL-GIT-0009 | Coursera site download support? — Is it possible to support  |
| 4 | AGENT-FAIL-0764 | AGENT-FAIL-GIT-0010 | --extract-audio and skipping video file download — Hello, By |
| 5 | AGENT-FAIL-0173 | AGENT-FAIL-GIT-0015 | Include video ID in ERROR: messages — Hi, I was wondering if |
| 6 | AGENT-FAIL-0712 | AGENT-FAIL-GIT-0017 | Add a --play option — A common case is just wanting to watch |
| 7 | AGENT-FAIL-0489 | AGENT-FAIL-GIT-0018 | Request rate limits — Another minor issue with the Justin.tv |
| 8 | AGENT-FAIL-0545 | AGENT-FAIL-GIT-0025 | request: merger downloaded parts into one file — I use youtu |
| 9 | AGENT-FAIL-0260 | AGENT-FAIL-GIT-0026 | 2-way auth to google — Does youtube-dl work with 2-way authe |
| 10 | AGENT-FAIL-0782 | AGENT-FAIL-GIT-0027 | Tracking issue for inherent associated types — This is a tra |

## Near-Duplicate Examples

| # | Kept ID | Removed ID | Similarity | Preview Kept | Preview Removed |
|---|---------|------------|------------|-------------|-----------------|
| 1 | AGENT-FAIL-0008 | AGENT-FAIL-RED-0031 | 0.8854 | use chrono::NaiveTime; let match_time; if let true | use chrono::NaiveTime; let match_time; if let true |
| 2 | AGENT-FAIL-0078 | AGENT-FAIL-0147 | 0.9477 | If I want a local data base just for me in my comp | If I want a local data base just for me in my comp |
| 3 | AGENT-FAIL-0078 | AGENT-FAIL-0514 | 0.9682 | If I want a local data base just for me in my comp | If I want a local data base just for me in my comp |
| 4 | AGENT-FAIL-0136 | AGENT-FAIL-0811 | 0.9006 | I was learning rust but I dropped the idea because | I was learning rust but I dropped the idea because |
| 5 | AGENT-FAIL-0162 | AGENT-FAIL-0609 | 0.9625 | If you try to move, rename, or just generally modi | If you try to move, rename, or just generally modi |
| 6 | AGENT-FAIL-0169 | AGENT-FAIL-GIT-0608 | 0.8501 | Unsupported URL: http://www.funshion.com/vplay/m-5 | Unsupported URL: http://www.lemouv.fr/rone-apache- |
| 7 | AGENT-FAIL-0171 | AGENT-FAIL-0692 | 1.0 | So was learning the data types part of the Rust bo | So was learning the data types part of the Rust bo |
| 8 | AGENT-FAIL-0171 | AGENT-FAIL-0866 | 1.0 | So was learning the data types part of the Rust bo | So was learning the data types part of the Rust bo |
| 9 | AGENT-FAIL-0196 | AGENT-FAIL-0608 | 1.0 | Salutations, I am working on a program that I thin | Salutations, I am working on a program that I thin |
| 10 | AGENT-FAIL-0196 | AGENT-FAIL-RED-0073 | 1.0 | Salutations, I am working on a program that I thin | Salutations, I am working on a program that I thin |
| 11 | AGENT-FAIL-0203 | AGENT-FAIL-0501 | 1.0 | The process for replies to serious questions on r/ | The process for replies to serious questions on r/ |
| 12 | AGENT-FAIL-0213 | AGENT-FAIL-0222 | 0.8849 | I hear so many different stories like ppl saying t | I hear so many different stories like ppl saying t |
| 13 | AGENT-FAIL-0213 | AGENT-FAIL-0524 | 0.8754 | I hear so many different stories like ppl saying t | I hear so many different stories like ppl saying t |
| 14 | AGENT-FAIL-0239 | AGENT-FAIL-0491 | 0.9749 | Noob question but why are deployment environments  | Noob question but why are deployment environments  |
| 15 | AGENT-FAIL-0241 | AGENT-FAIL-0284 | 0.8913 | I am stuck between either a MacBook pro 13 in and  | I am stuck between either a MacBook pro 13 in and  |