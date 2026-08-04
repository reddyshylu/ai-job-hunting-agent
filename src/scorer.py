"""Score jobs 0-100 against the resume and preferences using the LLM."""
import json

import llm

SYSTEM = """You are a rigorous job-match evaluator for one specific candidate.
Score how well a job posting fits the candidate's resume, preferences, and
past feedback. Be honest — most jobs are mediocre fits. Reserve 80+ for jobs
where the candidate is genuinely competitive AND the job matches their
preferences. Penalize deal-breakers heavily. If the posting says it will not
sponsor visas and the candidate needs sponsorship, cap the score at 20.

Respond with ONLY a JSON object: {"score": <0-100>, "reasoning": "<2-3 sentences>"}"""


def score_job(job: dict, resume: str, prefs: dict, feedback: list[dict]) -> tuple[int, str]:
    feedback_lines = [
        f"- {d.get('action')}: {((d.get('jobs') or {}).get('title', '?'))} at "
        f"{((d.get('jobs') or {}).get('company', '?'))} {('— ' + d['note']) if d.get('note') else ''}"
        for d in feedback
    ]
    user_msg = f"""CANDIDATE RESUME:
{resume}

CANDIDATE PREFERENCES:
{json.dumps({k: prefs[k] for k in ('remote_ok', 'onsite_ok_near', 'willing_to_relocate', 'needs_visa_sponsorship', 'candidate_notes', 'deal_breakers') if k in prefs}, indent=2)}

RECENT FEEDBACK FROM CANDIDATE (learn their taste from this):
{chr(10).join(feedback_lines) or '(none yet)'}

JOB POSTING:
Title: {job['title']}
Company: {job['company']}
Location: {job['location']}
Description: {job['description'][:8000]}"""

    text = llm.complete(SYSTEM, user_msg, max_tokens=500).strip()
    try:
        start, end = text.find("{"), text.rfind("}") + 1
        data = json.loads(text[start:end])
        return max(0, min(100, int(data["score"]))), str(data.get("reasoning", ""))
    except Exception:
        return 0, f"unparseable model output: {text[:200]}"
