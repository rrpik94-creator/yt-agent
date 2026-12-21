import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE_FILE = ROOT / "state" / "published.json"
WORK_DIR = Path(os.getenv("WORK_DIR", "/tmp/yt_work"))

# --- Brain (Gemini free tier) ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# --- Content ---
LANGUAGE = os.getenv("CONTENT_LANGUAGE", "Arabic (simple Modern Standard Arabic, easy for kids to follow)")
AUDIENCE = os.getenv("AUDIENCE", "children aged 4 to 9")
SLOT_THEMES = {
    "morning": "a funny, energetic story with animal characters that teaches a good value (sharing, honesty, kindness, teamwork)",
    "afternoon": "a fun educational story for kids (letters, numbers, colors, shapes, nature, simple science, healthy habits) told through a small adventure",
    "evening": "a calm, warm bedtime story with a gentle ending that helps kids relax",
}

# --- Voice ---
TTS_VOICE = os.getenv("TTS_VOICE", "ar-SA-HamzaNeural")
TTS_RATE = os.getenv("TTS_RATE", "-5%")

# --- Video ---
WIDTH, HEIGHT, FPS = 1080, 1920, 25
MIN_WORDS, MAX_WORDS = 300, 430   # ~2 to 3 minutes of Arabic narration

# --- YouTube ---
PRIVACY = os.getenv("PRIVACY_STATUS", "public")
MADE_FOR_KIDS = os.getenv("MADE_FOR_KIDS", "true").lower() == "true"
YT_CLIENT_ID = os.getenv("YT_CLIENT_ID", "")
YT_CLIENT_SECRET = os.getenv("YT_CLIENT_SECRET", "")
YT_REFRESH_TOKEN = os.getenv("YT_REFRESH_TOKEN", "")
