"""Provider-agnostic LLM call. Uses Anthropic if ANTHROPIC_API_KEY is set,
otherwise Gemini via GEMINI_API_KEY."""
import time

import requests

from config import (ANTHROPIC_API_KEY, ANTHROPIC_MODEL,
                    GEMINI_API_KEY, GEMINI_MODEL)


def complete(system: str, user: str, max_tokens: int = 1000) -> str:
    if ANTHROPIC_API_KEY:
        import anthropic
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        resp = client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return resp.content[0].text

    if GEMINI_API_KEY:
        return _gemini(system, user, max_tokens)

    raise SystemExit("No LLM key in .env — set GEMINI_API_KEY or ANTHROPIC_API_KEY.")


def _gemini(system: str, user: str, max_tokens: int) -> str:
    for attempt in range(6):
        resp = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
            params={"key": GEMINI_API_KEY},
            json={
                "system_instruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": {
                    "maxOutputTokens": max_tokens,
                    "thinkingConfig": {"thinkingBudget": 0},
                },
            },
            timeout=180,
        )
        if resp.status_code in (429, 500, 503) and attempt < 5:
            wait = 20 * (attempt + 1)
            print(f"[llm] Gemini {resp.status_code}, retrying in {wait}s")
            time.sleep(wait)
            continue
        resp.raise_for_status()
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    raise RuntimeError("Gemini kept rate-limiting after 6 attempts")
