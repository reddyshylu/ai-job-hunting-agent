"""Daily run: scrape -> dedupe -> score -> digest -> auto-tailor top matches.

Scheduled via Windows Task Scheduler (see scripts/setup_windows_tasks.ps1).
"""
from datetime import date

import config
from config import load_preferences, load_resume
from db import (insert_new_jobs, recent_decisions, save_score,
                log_resume_version)
from scraper import scrape_jobs
from scorer import score_job
from tailor import tailor_resume
from telegram_bot import send_message, send_document, save_state

config.require("APIFY_TOKEN", "SUPABASE_URL", "SUPABASE_ANON_KEY",
               "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID")


def run_daily() -> None:
    prefs = load_preferences()
    resume = load_resume()

    scraped = scrape_jobs(prefs)
    new_jobs = insert_new_jobs(scraped)
    if not new_jobs:
        send_message("☀️ Job agent: no new postings today. Same time tomorrow.")
        return

    feedback = recent_decisions()
    for job in new_jobs:
        score, reasoning = score_job(job, resume, prefs, feedback)
        job["score"], job["score_reasoning"] = score, reasoning
        save_score(job["id"], score, reasoning)
        print(f"[score] {score:>3}  {job['title']} @ {job['company']}")

    top_n = int(prefs.get("top_matches_daily", 5))
    top = sorted(new_jobs, key=lambda j: j["score"], reverse=True)[:top_n]

    lines = [f"☀️ Top {len(top)} matches for {date.today():%b %d} "
             f"(from {len(new_jobs)} new jobs):", ""]
    state = {}
    for i, job in enumerate(top, 1):
        state[str(i)] = job["id"]
        lines += [
            f"{i}. [{job['score']}] {job['title']} — {job['company']}",
            f"   📍 {job['location']}",
            f"   💡 {job['score_reasoning']}",
            f"   🔗 {job['job_url']}",
            "",
        ]
    lines.append('Reply: "tailor N" · "skip N" · "applied N" · "details N"')
    send_message("\n".join(lines))
    save_state(state)

    # auto-tailor the very top matches so applying is one tap away
    for i, job in enumerate(top[: int(prefs.get("auto_tailor_top", 3))], 1):
        try:
            path, data = tailor_resume(job, resume)
            log_resume_version(job["id"], job["company"], path)
            caption = (f"#{i} {job['company']} — ATS resume ready.\n"
                       f"Keywords: {', '.join(data.get('ats_keywords_used', [])[:8])}\n"
                       f"Be ready for: {data.get('gaps_to_mention', 'n/a')}\n"
                       f"Apply: {job['job_url']}")
            send_document(path, caption)
        except Exception as e:
            print(f"[tailor] failed for {job['company']}: {e}")


if __name__ == "__main__":
    run_daily()
