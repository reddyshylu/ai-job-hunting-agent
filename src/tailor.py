"""Tailor the master resume to a specific job and write an ATS-safe .docx.

The master resume is never modified. Tailoring reorders, rephrases, and
re-emphasizes REAL experience using the job description's own vocabulary.
Fabricating skills, titles, dates, or accomplishments is forbidden.
"""
import json
import re
from datetime import date

from docx import Document
from docx.shared import Pt

import llm
from config import OUTPUT_DIR

SYSTEM = """You tailor one candidate's resume to one job posting so it passes
ATS keyword screening and reads compellingly to a human recruiter.

HARD RULES:
- NEVER invent skills, employers, titles, dates, degrees, or metrics that are
  not in the master resume. You may only reorder, rephrase, merge, cut, and
  re-emphasize what is already there.
- Mirror the job description's exact terminology where the candidate genuinely
  has the skill (e.g. if the JD says "LLM applications" and the resume says
  "RAG pipelines", use both).
- Rewrite the professional summary for THIS job in 3-4 lines.
- Order bullets so the most relevant appear first. Cut weak/irrelevant bullets.
- Keep it to what fits ~2 pages. Plain text bullets, no tables or graphics.

Respond with ONLY a JSON object:
{
  "file_label": "<CompanyName_Role, filesystem-safe>",
  "summary": "<tailored professional summary>",
  "skills": [{"category": "<name>", "items": "<comma-separated>"}],
  "sections": [
    {"heading": "RELEVANT PROJECTS" | "PROFESSIONAL EXPERIENCE" | "PUBLICATIONS" | "EDUCATION" | "CERTIFICATIONS",
     "entries": [{"title": "<line 1: role/project — org>", "subtitle": "<tech or dates line, optional>", "bullets": ["..."]}]}
  ],
  "ats_keywords_used": ["<keywords from the JD you worked in>"],
  "gaps_to_mention": "<1-2 honest gaps the candidate should be ready to address, for the Telegram note>"
}"""

CONTACT = None  # set from master resume header at runtime


def tailor_resume(job: dict, resume: str) -> tuple[str, dict]:
    """Returns (docx_path, tailor_data)."""
    user_msg = f"""MASTER RESUME:
{resume}

JOB POSTING:
Title: {job['title']}
Company: {job['company']}
Location: {job['location']}
Description: {job['description'][:8000]}"""

    text = llm.complete(SYSTEM, user_msg, max_tokens=6000).strip()
    data = json.loads(text[text.find("{"): text.rfind("}") + 1])

    contact_lines = [l.strip() for l in resume.strip().splitlines()[:3] if l.strip()]
    path = _build_docx(data, contact_lines, job)
    return path, data


def _build_docx(data: dict, contact_lines: list[str], job: dict) -> str:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)

    name = doc.add_paragraph()
    run = name.add_run(contact_lines[0] if contact_lines else "")
    run.bold = True
    run.font.size = Pt(16)
    for line in contact_lines[1:]:
        doc.add_paragraph(line)

    def heading(text: str):
        p = doc.add_paragraph()
        r = p.add_run(text.upper())
        r.bold = True
        r.font.size = Pt(12)

    heading("Professional Summary")
    doc.add_paragraph(data["summary"])

    heading("Technical Skills")
    for group in data.get("skills", []):
        p = doc.add_paragraph(style="List Bullet")
        r = p.add_run(f"{group['category']}: ")
        r.bold = True
        p.add_run(group["items"])

    for section in data.get("sections", []):
        heading(section["heading"])
        for entry in section.get("entries", []):
            p = doc.add_paragraph()
            p.add_run(entry["title"]).bold = True
            if entry.get("subtitle"):
                doc.add_paragraph(entry["subtitle"]).runs[0].italic = True
            for bullet in entry.get("bullets", []):
                doc.add_paragraph(bullet, style="List Bullet")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    label = re.sub(r"[^A-Za-z0-9_-]", "_", data.get("file_label") or job["company"])[:60]
    path = OUTPUT_DIR / f"Resume_{label}_{date.today().isoformat()}.docx"
    doc.save(path)
    return str(path)
