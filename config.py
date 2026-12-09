import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", str(BASE_DIR / "output")))
VIDEOS_DIR = OUTPUT_DIR / "videos"
AUDIO_DIR = OUTPUT_DIR / "audio"
SCRIPTS_DIR = OUTPUT_DIR / "scripts"

for folder in (OUTPUT_DIR, VIDEOS_DIR, AUDIO_DIR, SCRIPTS_DIR):
    folder.mkdir(parents=True, exist_ok=True)

YOUTUBE_CLIENT_SECRETS = os.getenv("YOUTUBE_CLIENT_SECRETS", "client_secrets.json")
YOUTUBE_TOKEN = os.getenv("YOUTUBE_TOKEN", "token.json")
VIDEO_LANGUAGE = os.getenv("VIDEO_LANGUAGE", "en-US")
VOICE = os.getenv("VOICE", "en-US-JennyNeural")
COUNTRY = os.getenv("COUNTRY", "US")
YOUTUBE_CATEGORY_ID = os.getenv("YOUTUBE_CATEGORY_ID", "22")
DEFAULT_TAGS = [
    tag.strip()
    for tag in os.getenv(
        "DEFAULT_TAGS", "jobs,usa,career,trending,shorts,youtube shorts"
    ).split(",")
    if tag.strip()
]
AUTO_UPLOAD = os.getenv("AUTO_UPLOAD", "false").lower() in {"1", "true", "yes"}

# Shorts format: 9:16 vertical
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 30

# Job-related seed keywords for Google Trends
JOB_SEED_KEYWORDS = [
    "jobs in usa",
    "highest paying jobs",
    "remote jobs usa",
    "tech jobs usa",
    "nursing jobs usa",
    "ai jobs",
    "work from home jobs",
    "usa job market",
    "career change",
    "job interview tips",
]
