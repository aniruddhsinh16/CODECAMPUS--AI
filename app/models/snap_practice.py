from datetime import datetime, timezone
from app.extensions import db


class SnapPracticeQuestion(db.Model):
    __tablename__ = "snap_practice_questions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    topic = db.Column(db.String(120), nullable=False, index=True)
    question = db.Column(db.Text, nullable=False)
    options = db.Column(db.JSON, nullable=False)
    correct_answer = db.Column(db.String(1), nullable=False)
    explanation = db.Column(db.Text, nullable=False)
    language = db.Column(db.String(20), nullable=False, default="English")
    created_at = db.Column(db.DateTime(timezone=True),
                           default=lambda: datetime.now(timezone.utc), nullable=False)


class StudentMistake(db.Model):
    __tablename__ = "student_mistakes"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    practice_question_id = db.Column(db.Integer, db.ForeignKey("snap_practice_questions.id"),
                                     nullable=False, unique=True)
    topic = db.Column(db.String(120), nullable=False)
    question = db.Column(db.Text, nullable=False)
    selected_answer = db.Column(db.String(1000), nullable=False)
    correct_answer = db.Column(db.String(1000), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True),
                           default=lambda: datetime.now(timezone.utc), nullable=False)

    __table_args__ = (
        db.Index("ix_student_mistakes_owner_topic", "user_id", "topic"),
    )
