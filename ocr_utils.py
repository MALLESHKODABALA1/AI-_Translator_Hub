from pathlib import Path
from functools import lru_cache
import re

import cv2
import numpy as np
import pytesseract
from pytesseract import TesseractNotFoundError
from PIL import Image


COMMON_TESSERACT_PATHS = (
    Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
    Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
)


TESSERACT_LANGUAGE_CODES = {
    "en": "eng",
    "hi": "hin",
    "es": "spa",
    "fr": "fra",
    "de": "deu",
    "it": "ita",
    "pt": "por",
    "ru": "rus",
    "ja": "jpn",
    "ko": "kor",
    "zh": "chi_sim",
    "ar": "ara",
    "bn": "ben",
    "ta": "tam",
    "te": "tel",
    "mr": "mar",
    "gu": "guj",
    "kn": "kan",
    "ml": "mal",
    "pa": "pan",
    "ur": "urd",
}


EASYOCR_LANGUAGE_CODES = {
    "hi": "hi",
    "es": "es",
    "fr": "fr",
    "de": "de",
    "it": "it",
    "pt": "pt",
    "ru": "ru",
    "ja": "ja",
    "ko": "ko",
    "zh": "ch_sim",
    "ar": "ar",
    "bn": "bn",
    "ta": "ta",
    "te": "te",
    "mr": "mr",
    "gu": "gu",
    "kn": "kn",
    "ml": "ml",
    "pa": "pa",
    "ur": "ur",
}


DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
KANNADA_RE = re.compile(r"[\u0C80-\u0CFF]")
INDIC_SCRIPT_RE = re.compile(
    r"[\u0900-\u097F\u0980-\u09FF\u0A00-\u0A7F\u0A80-\u0AFF"
    r"\u0B80-\u0BFF\u0C00-\u0C7F\u0C80-\u0CFF\u0D00-\u0D7F]"
)
LOW_VALUE_OCR_RE = re.compile(r"^[\W\d_]+$")
HINDI_OCR_REPLACEMENTS = {
    "समक्ष": "समझ",
    "समञ्": "समझ",
    "समञ्न": "समझ",
    "हमे": "हमें",
    "हादसो": "हादसों",
    "रकलौते": "इकलौते",
    "उकलौते": "इकलौते",
    "हकलौते": "इकलौते",
    "गवार": "गवाह",
    "हे॰": "हैं",
    "हे.": "हैं",
}


LATIN_WORD_RE = re.compile(r"[A-Za-z]{2,}")
LATIN_TOKEN_RE = re.compile(r"\b[A-Za-z]+\b")
OCR_SYMBOL_RE = re.compile(
    r"[^A-Za-z0-9\s.,!?'\-\u0900-\u097F\u0980-\u09FF\u0A00-\u0A7F"
    r"\u0A80-\u0AFF\u0B80-\u0BFF\u0C00-\u0C7F\u0C80-\u0CFF\u0D00-\u0D7F]"
)
COMMON_SHORT_ENGLISH_WORDS = {"a", "i", "am", "an", "as", "at", "be", "by", "do", "go", "he", "if", "in", "is", "it", "me", "my", "no", "of", "on", "or", "so", "to", "up", "us", "we"}


for path in COMMON_TESSERACT_PATHS:
    if path.exists():
        pytesseract.pytesseract.tesseract_cmd = str(path)
        break


def configure_tesseract(app_config):
    tesseract_cmd = app_config.get("TESSERACT_CMD")
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        return

    for path in COMMON_TESSERACT_PATHS:
        if path.exists():
            pytesseract.pytesseract.tesseract_cmd = str(path)
            return


def _build_tesseract_language(source_language):
    if not source_language or source_language == "auto":
        return "eng"

    tesseract_language = TESSERACT_LANGUAGE_CODES.get(source_language, "eng")
    available_languages = set(pytesseract.get_languages(config=""))
    if tesseract_language not in available_languages:
        raise RuntimeError(
            f"Tesseract language data for '{source_language}' is not installed "
            f"({tesseract_language}.traineddata). Install that Tesseract language "
            "pack, then restart the app."
        )
    return tesseract_language


def _prepare_ocr_images(image):
    original_gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = original_gray
    height, width = gray.shape[:2]
    if max(height, width) < 1600:
        gray = cv2.resize(
            gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC
        )
    elif max(height, width) > 2800:
        scale = 2800 / max(height, width)
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    denoised = cv2.fastNlMeansDenoising(clahe, h=10)
    sharpened = cv2.filter2D(
        denoised,
        -1,
        np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]]),
    )
    thresholded = cv2.threshold(
        sharpened, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )[1]
    adaptive = cv2.adaptiveThreshold(
        sharpened,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11,
    )
    inverted_thresholded = cv2.bitwise_not(thresholded)
    images = [original_gray, gray, clahe, sharpened, thresholded, adaptive, inverted_thresholded]
    return images


@lru_cache(maxsize=8)
def _get_easyocr_reader(language):
    import easyocr

    languages = [language]
    if language != "en":
        languages.append("en")
    return easyocr.Reader(languages, gpu=False, verbose=False)


def _extract_with_easyocr(image_path, source_language, image=None):
    easyocr_language = EASYOCR_LANGUAGE_CODES.get(source_language)
    if not easyocr_language:
        raise RuntimeError(
            f"EasyOCR is not configured for source language '{source_language}'."
        )

    try:
        reader = _get_easyocr_reader(easyocr_language)
        inputs = [str(image_path)]

        candidates = []
        for ocr_input in inputs:
            results = reader.readtext(ocr_input, detail=1, paragraph=False)
            text = _easyocr_results_to_text(results, source_language)
            if text:
                candidates.append(text)
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "EasyOCR is required for non-English image OCR. Install it with "
            "`pip install easyocr`, then restart the app."
        ) from exc

    text = max(
        candidates,
        key=lambda candidate: _score_language_ocr_text(candidate, source_language),
        default="",
    )
    if source_language == "hi":
        text = _clean_hindi_ocr_text(text)
    return text


def _easyocr_results_to_text(results, source_language):
    ordered_results = sorted(results, key=lambda item: (item[0][0][1], item[0][0][0]))
    minimum_confidence = 0.12 if source_language in {"hi", "kn"} else 0.25
    text = "\n".join(
        text.strip()
        for _box, text, confidence in ordered_results
        if text.strip() and confidence >= minimum_confidence
    ).strip()
    return text


def _clean_hindi_ocr_text(text):
    cleaned = text
    for wrong, right in HINDI_OCR_REPLACEMENTS.items():
        cleaned = cleaned.replace(wrong, right)
    cleaned = re.sub(r"पाया\s+ह(\s+आज)", r"पाया है\1", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def _clean_english_ocr_text(text):
    lines = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or LOW_VALUE_OCR_RE.match(line):
            continue
        line = re.sub(r"\s+", " ", line)
        lines.append(line)
    return "\n".join(lines).strip()


def _score_ocr_text(text):
    if not text:
        return -1000
    latin_words = LATIN_WORD_RE.findall(text)
    latin_tokens = LATIN_TOKEN_RE.findall(text)
    indic_script_count = _count_indic_script(text)
    symbol_count = len(OCR_SYMBOL_RE.findall(text))
    short_word_noise = sum(
        1 for word in latin_tokens if len(word) <= 2 and word.lower() not in COMMON_SHORT_ENGLISH_WORDS
    )
    mixed_case_noise = sum(
        1 for word in latin_tokens if len(word) > 1 and not (word.islower() or word.istitle() or word.isupper())
    )
    word_count = len(re.findall(r"\w+", text, flags=re.UNICODE))
    return (
        (len(latin_words) * 10)
        + (word_count * 6)
        + (indic_script_count * 12)
        - (symbol_count * 8)
        - (short_word_noise * 18)
        - (mixed_case_noise * 20)
    )


def _score_language_ocr_text(text, source_language):
    if not text:
        return -1000

    score = _score_ocr_text(text)
    latin_words = len(LATIN_WORD_RE.findall(text))
    devanagari_count = _count_devanagari(text)
    kannada_count = _count_kannada(text)

    if source_language == "hi":
        score += devanagari_count * 45
        score -= kannada_count * 55
        score -= latin_words * 20
    elif source_language == "kn":
        score += kannada_count * 45
        score -= devanagari_count * 55
        score -= latin_words * 20
    elif source_language == "en":
        score += latin_words * 20
        score -= _count_indic_script(text) * 25

    return score


def _count_devanagari(text):
    return len(DEVANAGARI_RE.findall(text or ""))


def _count_kannada(text):
    return len(KANNADA_RE.findall(text or ""))


def _count_indic_script(text):
    return len(INDIC_SCRIPT_RE.findall(text or ""))


def _is_low_value_ocr_text(text):
    compact_lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    if not compact_lines:
        return True
    useful_lines = [line for line in compact_lines if not LOW_VALUE_OCR_RE.match(line)]
    return not useful_lines


def _extract_with_tesseract(image, source_language):
    language = _build_tesseract_language(source_language)
    ocr_results = []
    for processed_image in _prepare_ocr_images(image):
        pil_image = Image.fromarray(processed_image)
        for page_segmentation_mode in (3, 4, 6, 11, 12):
            text = pytesseract.image_to_string(
                pil_image,
                lang=language,
                config=f"--oem 3 --psm {page_segmentation_mode}",
            ).strip()
            if text:
                if source_language == "en":
                    text = _clean_english_ocr_text(text)
                ocr_results.append(text)
    return max(ocr_results, key=_score_ocr_text, default="")


def _extract_with_auto_ocr(image_path, image):
    candidates = []

    try:
        hindi_text = _extract_with_easyocr(image_path, "hi", image)
    except RuntimeError:
        hindi_text = ""
    if _count_devanagari(hindi_text) >= 4 and not _is_low_value_ocr_text(hindi_text):
        candidates.append(("hi", hindi_text))

    try:
        kannada_text = _extract_with_easyocr(image_path, "kn", image)
    except RuntimeError:
        kannada_text = ""
    if _count_kannada(kannada_text) >= 4 and not _is_low_value_ocr_text(kannada_text):
        candidates.append(("kn", kannada_text))

    english_text = _extract_with_tesseract(image, "en")
    if english_text and not _is_low_value_ocr_text(english_text):
        candidates.append(("en", english_text))

    if not candidates:
        return ""

    return max(
        candidates,
        key=lambda candidate: _score_language_ocr_text(candidate[1], candidate[0]),
    )[1]


def extract_text_from_image(image_path, source_language="en"):
    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError("Could not read the uploaded image.")

    try:
        if not source_language or source_language == "auto":
            return _extract_with_auto_ocr(image_path, image)

        if source_language and source_language not in ("auto", "en"):
            text = _extract_with_easyocr(image_path, source_language, image)
            if text:
                return text

        return _extract_with_tesseract(image, source_language)
    except TesseractNotFoundError as exc:
        raise RuntimeError(
            "Tesseract OCR is not installed or is not configured. Install it with "
            "`winget install UB-Mannheim.TesseractOCR`, then restart the app. If it "
            "is already installed, set TESSERACT_CMD in `.env` to the full path of "
            "tesseract.exe."
        ) from exc
