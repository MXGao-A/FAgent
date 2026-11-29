"""Minimal LLM client for ``python -m fagent mine auto``. No SDK needed.

Set one of
  ANTHROPIC_API_KEY  (+ optional FAGENT_MODEL, default claude-opus-5-5)
  OPENAI_API_KEY     (+ optional OPENAI_BASE_URL for any OpenAI-compatible server, FAGENT_MODEL)

The shipped runs were produced with ``prompt`` / ``respond`` instead (see the README), so this module is not
needed to reproduce or audit them. A round's reply is about 17,000 characters, hence the large ``max_tokens``.
"""
from __future__ import annotations

import json
import os
import urllib.request

TEMPERATURE = 0.3
MAX_TOKENS = 16000


def _post(url: str, headers: dict, body: dict) -> dict:
    req = urllib.request.Request(url, json.dumps(body).encode(), headers={"content-type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read())


def complete(prompt: str, max_tokens: int = MAX_TOKENS) -> str:
    if os.environ.get("ANTHROPIC_API_KEY"):
        out = _post("https://api.anthropic.com/v1/messages",
                    {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
                    {"model": os.environ.get("FAGENT_MODEL", "claude-opus-5-5"), "max_tokens": max_tokens,
                     "temperature": TEMPERATURE, "messages": [{"role": "user", "content": prompt}]})
        return "".join(b.get("text", "") for b in out["content"])
    if os.environ.get("OPENAI_API_KEY"):
        base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        out = _post(f"{base}/chat/completions", {"authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
                    {"model": os.environ.get("FAGENT_MODEL", "gpt-4o"), "temperature": TEMPERATURE, "max_tokens": max_tokens,
                     "messages": [{"role": "user", "content": prompt}]})
        return out["choices"][0]["message"]["content"]
    raise RuntimeError("set ANTHROPIC_API_KEY or OPENAI_API_KEY, or use `mine prompt` / `mine respond`")
