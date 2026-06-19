# Data Cleaning Report

**Date**: 2026-06-18 09:20:22

## Summary

- **Records Before Cleaning**: 1200
- **Records After Cleaning**: 1164
- **Total Removed**: 36 (3.0%)

## Removal Breakdown

| Reason | Count |
|--------|-------|
| Corrupted records | 0 |
| Empty/Near-empty queries | 0 |
| Low quality (short/non-informative) | 0 |
| Spam (promotional/repetitive) | 36 |

## Removal Combinations

| Reason Combination | Count |
|-------------------|-------|
| spam | 36 |

## Per-Source Impact

| Source Type | Before | After | Change |
|------------|--------|-------|--------|
| Bug Reports | 300 | 297 | -3 |
| GitHub Issues | 300 | 289 | -11 |
| Reddit QA | 300 | 294 | -6 |
| Stack Overflow | 300 | 284 | -16 |

## Text Length Statistics (After Cleaning)

- **Min length**: 15 chars
- **Max length**: 2003 chars
- **Mean length**: 693.2 chars
- **Median length**: 487 chars

## Cleaning Pipeline

The cleaning pipeline processes records in the following order:

1. **Corruption check**: Verify required fields exist and types are correct
2. **Empty/near-empty filter**: Remove records with blank user_query
3. **Text normalization**:
   - Unicode NFC normalization
   - Uniform line endings (\\n)
   - Strip leading/trailing whitespace
   - Collapse multiple spaces and blank lines
4. **Low-quality filter**: Remove records under 10 characters or with <20% alphabetic content
5. **Spam detection**: Check for excessive caps (>70% uppercase), repetitive chars, promotional patterns

## Sample Removed Records

- **AGENT-FAIL-GIT-0006** (spam): `--extract-audio progress — The following patch will send the encoding progress output from FFMPEG to`
- **AGENT-FAIL-GIT-0059** (spam): `Add support for http://www.streamago.tv/ — Thank you very much!`
- **AGENT-FAIL-GIT-0100** (spam): `Add support for www.tele-task.de — Example URL: http://www.tele-task.de/archive/video/real/129/`
- **AGENT-FAIL-GIT-0102** (spam): `Remove trackers by default — For tracking purposes google adds unique fields at container level to m`
- **AGENT-FAIL-GIT-0125** (spam): `Unsupported URL: http://www.fifa.com/worldcup/videos/highlights/match=300186483/index.html —`
- **AGENT-FAIL-GIT-0239** (spam): `Lifetime error messages should have better spans — This error has an arrow pointing where the lifeti`
- **AGENT-FAIL-GIT-0258** (spam): `Surpress, mark, or order superflous trait resolution type errors correctly — During a `rusti` sessio`
- **AGENT-FAIL-GIT-0264** (spam): `Method lookup goes down the auto-deref rabbit hole when it doesn't need to — Here's a pathological e`
- **AGENT-FAIL-GIT-0272** (spam): `x/build: set up a qemu builder — by **m@capitanio.org**: I noticed a significant improvements in the`
- **AGENT-FAIL-GIT-0278** (spam): `cmd/compile: include registerization info for gdb — What steps will reproduce the problem? foo.go: p`