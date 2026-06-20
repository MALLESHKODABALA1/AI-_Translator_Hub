# AI Translator Hub

A complete Flask translator app with text translation, browser voice input, text-to-speech, image OCR translation, and SQLite history.

## Features

- Text-to-text translation
- Voice input using the browser Web Speech API
- Speech output using gTTS, with browser speech synthesis fallback
- Image OCR using OpenCV preprocessing and pytesseract
- SQLite history with delete support
- Bootstrap 5 responsive UI
- Google Cloud Translation as the primary translation provider
- `deep-translator` fallback for local testing without Google Cloud credentials

## Setup

```bash
cd translator_hub
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.

## Google Cloud Translation Configuration

Google Cloud Translation requires a Google Cloud project, billing enabled, the Cloud Translation API enabled, and authentication configured.

1. Create or select a Google Cloud project.
2. Enable the Cloud Translation API.
3. Create a service account and download its JSON key, or use Application Default Credentials.
4. Set environment variables:

```bash
set GOOGLE_CLOUD_PROJECT=your-project-id
set GOOGLE_APPLICATION_CREDENTIALS=C:\path\to\service-account.json
set TRANSLATION_PROVIDER=google_cloud
```

PowerShell example:

```powershell
$env:GOOGLE_CLOUD_PROJECT="your-project-id"
$env:GOOGLE_APPLICATION_CREDENTIALS="C:\path\to\service-account.json"
$env:TRANSLATION_PROVIDER="google_cloud"
python app.py
```

You can also create a `.env` file in `translator_hub`:

```env
SECRET_KEY=replace-me
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_APPLICATION_CREDENTIALS=C:\path\to\service-account.json
TRANSLATION_PROVIDER=google_cloud
GOOGLE_TRANSLATE_LOCATION=global
```

The app uses the official `google-cloud-translate` Python client and calls Cloud Translation v3.

## Fallback Translation

For quick local testing without Google Cloud credentials, set:

```env
TRANSLATION_PROVIDER=deep_translator
```

If `TRANSLATION_PROVIDER=google_cloud` but Google credentials are missing or unavailable, the app automatically attempts the `deep-translator` fallback and shows a warning.

## Tesseract OCR Setup

`pytesseract` is a Python wrapper around the Tesseract OCR engine. You must install Tesseract separately.

Windows:

1. Install Tesseract OCR.
2. Add it to PATH, or set this in `.env`:

```env
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

Linux:

```bash
sudo apt install tesseract-ocr
```

macOS:

```bash
brew install tesseract
```

For accurate image translation, choose the actual source language in the image
form. English OCR uses Tesseract. Non-English OCR uses EasyOCR so Hindi,
Tamil, Telugu, and other supported scripts are read before the extracted text is
translated.

If you prefer to use Tesseract for non-English images too, install the matching
Tesseract language data. For example, Hindi images need `hin.traineddata`, Tamil
images need `tam.traineddata`, and Telugu images need `tel.traineddata`.

## Project Structure

```text
translator_hub/
|-- app.py
|-- requirements.txt
|-- config.py
|-- translator.py
|-- ocr_utils.py
|-- speech_utils.py
|-- models.py
|-- static/
|   |-- css/style.css
|   |-- js/main.js
|   `-- uploads/
`-- templates/
    |-- base.html
    |-- index.html
    |-- text_translate.html
    |-- voice_translate.html
    |-- image_translate.html
    `-- history.html
```

## References

- Google Cloud Translation Python client documentation: https://docs.cloud.google.com/translate/docs/reference/libraries/v3/python
- Google Cloud Translation text sample: https://docs.cloud.google.com/translate/docs/samples/translate-v3-translate-text
- pytesseract documentation: https://pypi.org/project/pytesseract/
