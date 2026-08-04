"""Telegram send/receive helpers."""
import json
from pathlib import Path

import requests

from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, STATE_PATH

API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"


def send_message(text: str) -> None:
    # Telegram caps messages at 4096 chars
    for chunk_start in range(0, len(text), 4000):
        requests.post(
            f"{API}/sendMessage",
            json={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": text[chunk_start:chunk_start + 4000],
                "disable_web_page_preview": True,
            },
            timeout=30,
        ).raise_for_status()


def send_document(path: str, caption: str = "") -> None:
    with open(path, "rb") as f:
        requests.post(
            f"{API}/sendDocument",
            data={"chat_id": TELEGRAM_CHAT_ID, "caption": caption[:1024]},
            files={"document": (Path(path).name, f)},
            timeout=120,
        ).raise_for_status()


def get_updates(offset: int | None = None, timeout: int = 50) -> list[dict]:
    params = {"timeout": timeout}
    if offset is not None:
        params["offset"] = offset
    resp = requests.get(f"{API}/getUpdates", params=params, timeout=timeout + 10)
    resp.raise_for_status()
    return resp.json().get("result", [])


# --- daily digest state: maps the numbers shown to the user -> job ids ---

def save_state(mapping: dict) -> None:
    STATE_PATH.write_text(json.dumps(mapping, indent=2), encoding="utf-8")


def load_state() -> dict:
    if not STATE_PATH.exists():
        return {}
    return json.loads(STATE_PATH.read_text(encoding="utf-8"))
