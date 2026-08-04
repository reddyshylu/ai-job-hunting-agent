"""One-time helper: prints your numeric chat id.

1. In Telegram, open your new bot and send it any message (e.g. "hi").
2. Run:  python src/get_chat_id.py
3. Put the printed number in .env as TELEGRAM_CHAT_ID.
"""
import config  # noqa: F401  (loads .env)
from telegram_bot import get_updates

config.require("TELEGRAM_BOT_TOKEN")

updates = get_updates(timeout=1)
if not updates:
    print("No messages found. Send your bot a message in Telegram first, then rerun.")
for u in updates:
    msg = u.get("message") or {}
    chat = msg.get("chat") or {}
    if chat.get("id"):
        print(f"chat_id: {chat['id']}   (from: {chat.get('first_name', '?')})")
