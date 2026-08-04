"""Listens for your Telegram replies and acts on them.

Commands (N = the number from the morning digest):
  tailor N     -> tailor resume for job N and send the .docx
  skip N       -> log that job N is not a fit (the scorer learns from this)
  applied N    -> log that you applied to job N
  details N    -> full description of job N
Anything else gets a short help reply.

Runs continuously; started at logon by Task Scheduler.
"""
import re
import time

import config
from config import load_resume
from db import get_job, log_decision, log_resume_version
from tailor import tailor_resume
from telegram_bot import (get_updates, send_message, send_document, load_state)

config.require("SUPABASE_URL", "SUPABASE_ANON_KEY",
               "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID")

HELP = ('Commands: "tailor N", "skip N", "applied N", "details N" — '
        "N is a number from today's digest.")


def job_from_number(n: str) -> dict | None:
    job_id = load_state().get(n)
    return get_job(job_id) if job_id else None


def handle(text: str) -> None:
    m = re.match(r"^\s*(tailor|skip|applied|not a fit|details)\s+(\d+)", text, re.I)
    if not m:
        send_message(HELP)
        return
    cmd, n = m.group(1).lower(), m.group(2)
    job = job_from_number(n)
    if not job:
        send_message(f"I don't have a job #{n} from today's digest.")
        return

    if cmd == "tailor":
        send_message(f"Tailoring your resume for {job['company']}…")
        path, data = tailor_resume(job, load_resume())
        log_resume_version(job["id"], job["company"], path)
        send_document(path, f"{job['company']} — ATS resume.\n"
                            f"Be ready for: {data.get('gaps_to_mention', 'n/a')}\n"
                            f"Apply: {job['job_url']}")
    elif cmd in ("skip", "not a fit"):
        log_decision(job["id"], "skip", f"user skipped: {job['title']}")
        send_message(f"Got it — skipping {job['company']}. I'll learn from this.")
    elif cmd == "applied":
        log_decision(job["id"], "applied", f"user applied: {job['title']}")
        send_message(f"🎉 Logged your application to {job['company']}. Good luck!")
    elif cmd == "details":
        send_message(f"{job['title']} — {job['company']}\n{job['location']}\n\n"
                     f"{job['description'][:3500]}\n\n{job['job_url']}")


def main() -> None:
    offset = None
    print("[listener] running — waiting for Telegram messages")
    while True:
        try:
            for update in get_updates(offset):
                offset = update["update_id"] + 1
                msg = update.get("message") or {}
                if str((msg.get("chat") or {}).get("id")) != str(config.TELEGRAM_CHAT_ID):
                    continue  # ignore anyone who isn't you
                if msg.get("text"):
                    handle(msg["text"])
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"[listener] error: {e}; retrying in 15s")
            time.sleep(15)


if __name__ == "__main__":
    main()
