import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "change-this-secret-key")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'translator_history.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB for video files
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "mp4", "avi", "mov", "mkv", "webm"}

    # Google Cloud Translation Advanced uses Application Default Credentials.
    GOOGLE_CLOUD_PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT", "")
    GOOGLE_TRANSLATE_LOCATION = os.getenv("GOOGLE_TRANSLATE_LOCATION", "global")

    # Set to "deep_translator" if you want to skip Google Cloud locally.
    TRANSLATION_PROVIDER = os.getenv("TRANSLATION_PROVIDER", "google_cloud")

    # Windows example:
    # TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
    TESSERACT_CMD = os.getenv("TESSERACT_CMD", "")
