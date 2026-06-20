from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


class TranslationHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    input_type = db.Column(db.String(20), nullable=False)
    source_language = db.Column(db.String(20), nullable=False)
    target_language = db.Column(db.String(20), nullable=False)
    original_text = db.Column(db.Text, nullable=False)
    translated_text = db.Column(db.Text, nullable=False)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
