"""Verifies every credential in .env actually works. Run: python scripts/check_setup.py"""
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import config  # noqa: E402


def check(name: str, fn) -> bool:
    try:
        detail = fn()
        print(f"[OK]   {name}{': ' + detail if detail else ''}")
        return True
    except Exception as e:
        print(f"[FAIL] {name}: {e}")
        return False


def apify():
    r = requests.get("https://api.apify.com/v2/users/me",
                     params={"token": config.APIFY_TOKEN}, timeout=30)
    r.raise_for_status()
    return f"account '{r.json()['data']['username']}'"


def gemini():
    import llm
    text = llm.complete("Reply with exactly: ready", "status check", max_tokens=2000)
    return f"model {config.GEMINI_MODEL} replied '{text.strip()[:40]}'"


def supabase():
    r = requests.get(f"{config.SUPABASE_URL}/rest/v1/agent_jobs",
                     headers={"apikey": config.SUPABASE_ANON_KEY,
                              "Authorization": f"Bearer {config.SUPABASE_ANON_KEY}"},
                     params={"select": "id", "limit": "1"}, timeout=30)
    if r.status_code == 404 or (r.status_code >= 400 and "does not exist" in r.text):
        raise RuntimeError("connected, but tables missing — run supabase/schema.sql in the SQL Editor")
    r.raise_for_status()
    return "connected, agent_jobs table exists"


def telegram():
    if not config.TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN not set yet")
    r = requests.get(f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/getMe", timeout=30)
    r.raise_for_status()
    return f"bot @{r.json()['result']['username']}"


results = [
    check("Apify", apify),
    check("LLM (Gemini/Anthropic)", gemini),
    check("Supabase", supabase),
    check("Telegram", telegram),
]
print(f"\n{sum(results)}/{len(results)} checks passed")
