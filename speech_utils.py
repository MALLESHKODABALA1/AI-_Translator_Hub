from pathlib import Path
from uuid import uuid4

from gtts import gTTS


def create_speech_file(text, language, output_dir):
    cleaned_text = (text or "").strip()
    if not cleaned_text:
        raise ValueError("No text was provided for speech.")

    Path(output_dir).mkdir(parents=True, exist_ok=True)
    filename = f"speech_{uuid4().hex}.mp3"
    output_path = Path(output_dir) / filename
    gTTS(text=cleaned_text, lang=language or "en").save(str(output_path))
    return filename
