# Cleaning Report — Phase 3

_Run date: 2026-06-18 · stage: cleaning_

## Pipeline

Each record passes through ordered heuristic gates: **incomplete** (missing/empty required fields) → **spam** (promotional keywords, URL density, caps ratio) → **low-information** (length floors, generic content) → **corrupted** (oversized/garbled). Survivors are **normalized** (whitespace, tool-name canonicalization, tag dedup). Detection is purely characteristic-based; injected labels are used only to *score* the cleaners afterward.

## Before / After

- Input records: **1876**
- Kept: **1872**
- Removed: **4** (0.2%)

## Removal reasons

| Reason | Removed |
|---|---|
| low_information | 3 |
| spam | 1 |

## Cleaner detection quality

Scored against intentionally injected dirty records (spam / incomplete / low-information):

- Injected dirty records: **0**
- True positives: 0 · False negatives: 0
- **Recall:** 1.000 · **Precision (vs dirty injects):** 0.000
- _Cleaners detect defects heuristically; the injected labels are used only to score detection, never to drive removal._

> Note: exact/near-duplicate injects are intentionally **not** handled here; they are removed in Phase 4 (dedup). Cleaning targets quality defects only.

