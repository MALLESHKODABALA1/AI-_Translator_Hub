from pathlib import Path
from uuid import uuid4

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from werkzeug.utils import secure_filename

from config import Config
from models import TranslationHistory, db
from ocr_utils import configure_tesseract, extract_text_from_image
from speech_utils import create_speech_file
from translator import LANGUAGES, TranslationService
from video_utils import process_video_to_text


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["UPLOAD_FOLDER"].mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    configure_tesseract(app.config)
    translation_service = TranslationService(app.config)

    with app.app_context():
        db.create_all()

    def allowed_file(filename):
        return (
            "." in filename
            and filename.rsplit(".", 1)[1].lower() in app.config["ALLOWED_EXTENSIONS"]
        )

    def save_history(input_type, source_language, target_language, original, translated):
        history = TranslationHistory(
            input_type=input_type,
            source_language=source_language,
            target_language=target_language,
            original_text=original,
            translated_text=translated,
        )
        db.session.add(history)
        db.session.commit()
        return history

    @app.route("/")
    def index():
        total_translations = TranslationHistory.query.count()
        recent_items = (
            TranslationHistory.query.order_by(TranslationHistory.created_at.desc())
            .limit(4)
            .all()
        )
        return render_template(
            "index.html",
            total_translations=total_translations,
            recent_items=recent_items,
        )

    @app.route("/text")
    def text_page():
        return render_template("text_translate.html", languages=LANGUAGES)

    @app.route("/translate-text", methods=["POST"])
    def translate_text():
        data = request.get_json(silent=True) or request.form
        source_language = data.get("source_language", "auto")
        target_language = data.get("target_language", "en")
        original_text = data.get("text", "")
        input_type = data.get("input_type", "text")

        try:
            translated_text, warning = translation_service.translate(
                original_text, source_language, target_language
            )
            save_history(
                input_type,
                source_language,
                target_language,
                original_text.strip(),
                translated_text,
            )
            return jsonify(
                {
                    "success": True,
                    "translated_text": translated_text,
                    "warning": warning,
                }
            )
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 400

    @app.route("/voice")
    def voice_page():
        return render_template("voice_translate.html", languages=LANGUAGES)

    @app.route("/image")
    def image_page():
        return render_template("image_translate.html", languages=LANGUAGES)

    @app.route("/video")
    def video_page():
        return render_template("video_translate.html", languages=LANGUAGES)

    @app.route("/translate-image", methods=["POST"])
    def translate_image():
        source_language = request.form.get("source_language", "auto")
        target_language = request.form.get("target_language", "en")
        image_file = request.files.get("image")

        if not image_file or image_file.filename == "":
            flash("Please choose an image to upload.", "danger")
            return redirect(url_for("image_page"))
        if not allowed_file(image_file.filename):
            flash("Only PNG, JPG, and JPEG images are allowed.", "danger")
            return redirect(url_for("image_page"))

        original_name = secure_filename(image_file.filename)
        suffix = Path(original_name).suffix.lower()
        filename = f"{uuid4().hex}{suffix}"
        image_path = app.config["UPLOAD_FOLDER"] / filename

        try:
            image_file.save(image_path)
            extracted_text = extract_text_from_image(image_path, source_language)
            if not extracted_text:
                raise ValueError("No readable text was found in the image.")

            translated_text, warning = translation_service.translate(
                extracted_text, source_language, target_language
            )
            save_history(
                "image",
                source_language,
                target_language,
                extracted_text,
                translated_text,
            )
            if warning:
                flash(warning, "warning")
            flash("Image translated successfully.", "success")
            return render_template(
                "image_translate.html",
                languages=LANGUAGES,
                preview_filename=filename,
                extracted_text=extracted_text,
                translated_text=translated_text,
                source_language=source_language,
                target_language=target_language,
            )
        except Exception as exc:
            flash(str(exc), "danger")
            return redirect(url_for("image_page"))

    @app.route("/translate-video", methods=["POST"])
    def translate_video():
        source_language = request.form.get("source_language", "en")
        target_language = request.form.get("target_language", "en")
        video_file = request.files.get("video")

        if not video_file or video_file.filename == "":
            flash("Please choose a video to upload.", "danger")
            return redirect(url_for("video_page"))
        if not allowed_file(video_file.filename):
            flash("Only MP4, AVI, MOV, MKV, and WebM videos are allowed.", "danger")
            return redirect(url_for("video_page"))

        original_name = secure_filename(video_file.filename)
        suffix = Path(original_name).suffix.lower()
        filename = f"{uuid4().hex}{suffix}"
        video_path = app.config["UPLOAD_FOLDER"] / filename

        try:
            video_file.save(video_path)
            
            # Map language codes to speech recognition language codes
            sr_language_map = {
                "en": "en-US",
                "hi": "hi-IN",
                "es": "es-ES",
                "fr": "fr-FR",
                "de": "de-DE",
                "it": "it-IT",
                "pt": "pt-PT",
                "ru": "ru-RU",
                "ja": "ja-JP",
                "ko": "ko-KR",
                "zh": "zh-CN",
                "ar": "ar-SA",
                "bn": "bn-IN",
                "ta": "ta-IN",
                "te": "te-IN",
                "mr": "mr-IN",
                "gu": "gu-IN",
                "kn": "kn-IN",
                "ml": "ml-IN",
                "pa": "pa-IN",
                "ur": "ur-PK",
            }
            sr_language = sr_language_map.get(source_language, "en-US")
            
            # Extract audio and convert to text
            extracted_text, _ = process_video_to_text(video_path, app.config["UPLOAD_FOLDER"], sr_language)
            
            if not extracted_text:
                raise ValueError("No speech was detected in the video.")

            translated_text, warning = translation_service.translate(
                extracted_text, source_language, target_language
            )
            save_history(
                "video",
                source_language,
                target_language,
                extracted_text,
                translated_text,
            )
            if warning:
                flash(warning, "warning")
            flash("Video translated successfully.", "success")
            return render_template(
                "video_translate.html",
                languages=LANGUAGES,
                video_filename=filename,
                extracted_text=extracted_text,
                translated_text=translated_text,
                source_language=source_language,
                target_language=target_language,
            )
        except Exception as exc:
            flash(str(exc), "danger")
            return redirect(url_for("video_page"))

    @app.route("/history")
    def history():
        items = TranslationHistory.query.order_by(
            TranslationHistory.created_at.desc()
        ).all()
        return render_template("history.html", items=items, languages=LANGUAGES)

    @app.route("/delete-history/<int:id>", methods=["POST"])
    def delete_history(id):
        item = TranslationHistory.query.get_or_404(id)
        db.session.delete(item)
        db.session.commit()
        flash("History item deleted.", "success")
        return redirect(url_for("history"))

    @app.route("/tts", methods=["POST"])
    def text_to_speech():
        data = request.get_json(silent=True) or {}
        text = data.get("text", "")
        language = data.get("language", "en")
        try:
            filename = create_speech_file(text, language, app.config["UPLOAD_FOLDER"])
            return jsonify(
                {"success": True, "audio_url": url_for("static", filename=f"uploads/{filename}")}
            )
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 400

    @app.errorhandler(413)
    def too_large(_error):
        flash("The uploaded file is too large. Please use a file under 100 MB.", "danger")
        return redirect(url_for("image_page"))

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
