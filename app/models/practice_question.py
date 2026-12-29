from datetime import datetime, timezone
from app.extensions import db


class PracticeQuestion(db.Model):
    __tablename__ = "practice_questions"

    id = db.Column(db.Integer, primary_key=True)
    seed_key = db.Column(db.String(120), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    question = db.Column(db.Text, nullable=False)
    subject = db.Column(db.String(100), nullable=False, index=True)
    topic = db.Column(db.String(120), nullable=False)
    difficulty = db.Column(db.String(20), nullable=False)
    options = db.Column(db.JSON, nullable=False)
    correct_option = db.Column(db.String(1), nullable=False)
    answer = db.Column(db.Text, nullable=False)
    explanation = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False,
                           default=lambda: datetime.now(timezone.utc))
