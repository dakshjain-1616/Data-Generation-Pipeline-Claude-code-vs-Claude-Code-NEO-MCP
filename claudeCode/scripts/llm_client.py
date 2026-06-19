#!/usr/bin/env python3
"""
llm_client.py — OpenRouter (OpenAI-compatible) chat client, stdlib-only.

Used by extract.py to turn raw scraped issue text into structured benchmark
records. Provider is OpenRouter; swapping models is a config/env change, not a
code change.

Credentials policy (per build requirements): the ONLY required credential for a
real run is a GitHub token. The LLM key is OPTIONAL — if OPENROUTER_API_KEY is
absent, callers fall back to the deterministic heuristic extractor. This module
only handles transport; it raises LLMUnavailable when no key is configured so the
caller can choose the fallback.
"""
import json
import os
import time
import urllib.request
import urllib.error

import common as C

ECFG = C.CONFIG["extraction"]


class LLMUnavailable(Exception):
    pass


def available():
    return bool(os.environ.get(ECFG["api_key_env"]))


def _post(payload, model, timeout):
    key = os.environ.get(ECFG["api_key_env"])
    if not key:
        raise LLMUnavailable(f"{ECFG['api_key_env']} not set")
    url = ECFG["base_url"].rstrip("/") + "/chat/completions"
    body = json.dumps({**payload, "model": model}).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        # OpenRouter attribution headers (optional but recommended)
        "HTTP-Referer": ECFG.get("referer", ""),
        "X-Title": ECFG.get("title", ""),
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def chat_json(system, user, model=None, temperature=None, max_tokens=None):
    """Call OpenRouter and parse a single JSON object from the reply.

    Tries the primary model, then config fallback_models, with exponential
    backoff on 429/5xx. Returns a dict. Raises LLMUnavailable if no key.
    """
    # Primary model only by default: per-item failures degrade to the heuristic
    # extractor (in extract.py), which is far cheaper than a long fallback-model
    # chain that can wedge the whole concurrent run on a few bad items.
    models = [model or ECFG["model"]]
    payload = {
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "temperature": ECFG["temperature"] if temperature is None else temperature,
        "max_tokens": ECFG["max_tokens"] if max_tokens is None else max_tokens,
        "response_format": {"type": "json_object"},
    }
    last_err = None
    for m in models:
        for attempt in range(ECFG["max_retries"]):
            try:
                resp = _post(payload, m, ECFG["request_timeout_s"])
                text = resp["choices"][0]["message"]["content"]
                return _parse_json(text), {"model": m}
            except LLMUnavailable:
                raise
            except urllib.error.HTTPError as e:
                last_err = e
                if e.code in (429, 500, 502, 503, 529):
                    time.sleep(min(2 ** attempt, 8))
                    continue
                break  # non-retryable -> try next model
            except Exception as e:  # noqa: BLE001
                last_err = e
                time.sleep(min(2 ** attempt, 8))
        # fall through to next model
    raise RuntimeError(f"OpenRouter call failed across models {models}: {last_err}")


def _parse_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```", 2)[1]
        if text.startswith("json"):
            text = text[4:]
    # grab the outermost {...}
    a, b = text.find("{"), text.rfind("}")
    if a != -1 and b != -1:
        text = text[a:b + 1]
    return json.loads(text)
