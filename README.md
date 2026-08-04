# AI Job-Hunting Agent 🤖

A personal AI agent that hunts for jobs **every single day**: it scrapes fresh LinkedIn
postings, scores each one against my resume with Claude, tailors an ATS-optimized
resume for the top matches, and delivers everything to my phone via Telegram —
so applying takes one tap.

Inspired by [Abhijay Vuyyuru's "Build Your Own AI Job-Hunting Agent"](https://abhijayvuyyuru.substack.com/p/build-your-own-ai-job-hunting-agent),
extended with automatic ATS resume tailoring and a prepare-and-approve applying workflow.

## Architecture

```mermaid
flowchart LR
    A[Task Scheduler\ndaily 7 AM] --> B[Apify\nLinkedIn scraper]
    B --> C[Supabase\ndedupe + memory]
    C --> D[Claude\nscore 0-100 per job]
    D --> E[Claude\nATS resume tailoring]
    E --> F[Telegram\ntop 5 + resumes + links]
    F --> G[Me\n1-tap review & apply]
    G -->|skip / applied feedback| C
```

**Five components:**

| Component | Role |
|---|---|
| Windows Task Scheduler | Wakes the agent at 7 AM daily; listener starts at logon |
| Apify | Scrapes last-24h LinkedIn postings for my search keywords |
| Claude API | Scores every job against my resume + learned preferences; tailors resumes |
| Supabase | Remembers every job, my skip/applied decisions, and resume versions |
| Telegram bot | Morning digest, tailored `.docx` resumes, two-way commands |

## What a morning looks like

1. **7:00 AM** — agent scrapes ~100 fresh postings, dedupes against everything it has ever seen.
2. Each new job is scored 0–100 with reasoning (my past "skip" feedback is in the prompt, so it learns my taste).
3. Telegram digest arrives: top 5 jobs with score, reasoning, and link.
4. The top 3 arrive with a **tailored, ATS-safe resume already attached** — JD keywords worked in, honest gaps flagged, apply link included.
5. I reply `tailor 4`, `skip 5`, `applied 1`, or `details 2` right from my phone.

## Design principles

- **Master resume is read-only.** Tailored versions are new files (`Resume_Company_Role_date.docx`).
- **No fabrication.** The tailoring prompt hard-forbids inventing skills, dates, titles, or metrics — it only reorders, rephrases, and re-emphasizes real experience.
- **Human applies, always.** The agent prepares everything but never submits an application or messages a recruiter. This keeps quality high and avoids LinkedIn automation bans.
- **Least-privilege database.** The agent holds only Supabase's publishable key with row-level-security policies; it cannot delete anything, and the `service_role` secret is never in the codebase.

## Setup

1. `pip install -r requirements.txt`
2. Copy `.env.example` → `.env` and fill in your five keys (Anthropic, Apify, Supabase URL + anon key, Telegram token).
3. In Supabase → SQL Editor, run `supabase/schema.sql`.
4. Put your resume at `profile/resume_master.md` and edit `profile/preferences.yaml`.
5. Message your bot once, then `python src/get_chat_id.py` → put the id in `.env`.
6. Test a full run: `python src/main.py`
7. Schedule it: `powershell -ExecutionPolicy Bypass -File scripts\setup_windows_tasks.ps1`

## Costs

- Apify: free tier covers modest daily scraping
- Supabase: free tier
- Claude API: a few cents per day (scoring ~50-100 jobs + 3 tailored resumes)
- Hosting: $0 (runs on my PC; `-StartWhenAvailable` catches missed runs)

## A note on scraping

LinkedIn's ToS prohibits scraping; this project deliberately keeps volume modest
(last-24-hours, a few dozen results per keyword) and applies through LinkedIn's
own UI by hand. Use at your own judgment.
