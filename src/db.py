"""Supabase REST helpers. Uses the publishable (anon) key only — never service_role."""
import requests

from config import SUPABASE_URL, SUPABASE_ANON_KEY

HEADERS = {
    "apikey": SUPABASE_ANON_KEY,
    "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
    "Content-Type": "application/json",
}


def _url(table: str) -> str:
    return f"{SUPABASE_URL}/rest/v1/{table}"


def insert_new_jobs(jobs: list[dict]) -> list[dict]:
    """Upsert by job_url; returns only rows that were actually new."""
    if not jobs:
        return []
    resp = requests.post(
        _url("agent_jobs"),
        headers={
            **HEADERS,
            "Prefer": "resolution=ignore-duplicates,return=representation",
        },
        params={"on_conflict": "job_url"},
        json=jobs,
        timeout=60,
    )
    resp.raise_for_status()
    new_rows = resp.json()
    print(f"[db] {len(new_rows)} new jobs (of {len(jobs)} scraped)")
    return new_rows


def save_score(job_id: int, score: int, reasoning: str) -> None:
    resp = requests.patch(
        _url("agent_jobs"),
        headers={**HEADERS, "Prefer": "return=minimal"},
        params={"id": f"eq.{job_id}"},
        json={"score": score, "score_reasoning": reasoning, "status": "scored"},
        timeout=30,
    )
    resp.raise_for_status()


def get_job(job_id: int) -> dict | None:
    resp = requests.get(
        _url("agent_jobs"), headers=HEADERS, params={"id": f"eq.{job_id}"}, timeout=30
    )
    resp.raise_for_status()
    rows = resp.json()
    return rows[0] if rows else None


def log_decision(job_id: int, action: str, note: str = "") -> None:
    resp = requests.post(
        _url("agent_decisions"),
        headers={**HEADERS, "Prefer": "return=minimal"},
        json={"job_id": job_id, "action": action, "note": note},
        timeout=30,
    )
    resp.raise_for_status()


def log_resume_version(job_id: int, company: str, file_name: str) -> None:
    resp = requests.post(
        _url("agent_resume_versions"),
        headers={**HEADERS, "Prefer": "return=minimal"},
        json={"job_id": job_id, "company": company, "file_name": file_name},
        timeout=30,
    )
    resp.raise_for_status()


def recent_decisions(limit: int = 30) -> list[dict]:
    """Recent skip/apply feedback so the scorer can learn the user's taste."""
    resp = requests.get(
        _url("agent_decisions"),
        headers=HEADERS,
        params={
            "select": "action,note,agent_jobs(title,company)",
            "order": "created_at.desc",
            "limit": str(limit),
        },
        timeout=30,
    )
    if resp.status_code != 200:
        return []
    return resp.json()
