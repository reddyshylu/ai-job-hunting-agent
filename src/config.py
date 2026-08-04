import os
import sys
from pathlib import Path

import truststore
truststore.inject_into_ssl()  # trust the Windows cert store (AV/proxy TLS interception)

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
APIFY_TOKEN = os.getenv("APIFY_TOKEN", "")
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

RESUME_PATH = ROOT / "profile" / "resume_master.md"
PREFS_PATH = ROOT / "profile" / "preferences.yaml"
STATE_PATH = ROOT / "state.json"
OUTPUT_DIR = ROOT / "output" / "resumes"


def load_preferences() -> dict:
    with open(PREFS_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_resume() -> str:
    if not RESUME_PATH.exists():
        sys.exit(f"Master resume not found at {RESUME_PATH}")
    return RESUME_PATH.read_text(encoding="utf-8")


def require(*names: str) -> None:
    missing = [n for n in names if not globals().get(n)]
    if missing:
        sys.exit(f"Missing values in .env: {', '.join(missing)} — copy .env.example to .env and fill them in.")
