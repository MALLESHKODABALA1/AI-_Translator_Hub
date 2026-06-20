from html import unescape

from deep_translator import GoogleTranslator
from google.api_core.exceptions import GoogleAPIError
from google.cloud import translate_v3


LANGUAGES = {
    "auto": "Auto Detect",
    "en": "English",
    "hi": "Hindi",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "it": "Italian",
    "pt": "Portuguese",
    "ru": "Russian",
    "ja": "Japanese",
    "ko": "Korean",
    "zh": "Chinese",
    "ar": "Arabic",
    "bn": "Bengali",
    "ta": "Tamil",
    "te": "Telugu",
    "mr": "Marathi",
    "gu": "Gujarati",
    "kn": "Kannada",
    "ml": "Malayalam",
    "pa": "Punjabi",
    "ur": "Urdu",
}


class TranslationService:
    def __init__(self, app_config):
        self.project_id = app_config.get("GOOGLE_CLOUD_PROJECT", "")
        self.location = app_config.get("GOOGLE_TRANSLATE_LOCATION", "global")
        self.provider = app_config.get("TRANSLATION_PROVIDER", "google_cloud")

    def translate(self, text, source_language, target_language):
        cleaned_text = (text or "").strip()
        if not cleaned_text:
            raise ValueError("Please enter text to translate.")
        if not target_language or target_language == "auto":
            raise ValueError("Please choose a target language.")

        if self.provider == "google_cloud":
            try:
                return self._translate_with_google_cloud(
                    cleaned_text, source_language, target_language
                )
            except Exception as exc:
                fallback_text = self._translate_with_deep_translator(
                    cleaned_text, source_language, target_language
                )
                return (
                    fallback_text,
                    "Google Cloud Translation was unavailable, so fallback translation was used.",
                )

        translated = self._translate_with_deep_translator(
            cleaned_text, source_language, target_language
        )
        return translated, "Fallback translation provider was used."

    def _translate_with_google_cloud(self, text, source_language, target_language):
        if not self.project_id:
            raise RuntimeError("GOOGLE_CLOUD_PROJECT is not configured.")

        client = translate_v3.TranslationServiceClient()
        parent = f"projects/{self.project_id}/locations/{self.location}"
        request = {
            "contents": [text],
            "target_language_code": target_language,
            "parent": parent,
            "mime_type": "text/plain",
        }
        if source_language and source_language != "auto":
            request["source_language_code"] = source_language

        try:
            response = client.translate_text(request=request)
        except GoogleAPIError as exc:
            raise RuntimeError(str(exc)) from exc

        if not response.translations:
            raise RuntimeError("No translation was returned by Google Cloud.")
        return response.translations[0].translated_text, ""

    def _translate_with_deep_translator(self, text, source_language, target_language):
        source = "auto" if not source_language or source_language == "auto" else source_language
        translated = GoogleTranslator(source=source, target=target_language).translate(text)
        return unescape(translated)
