
from datetime import datetime, timezone
from app.extensions import db


class StudentProgress(db.Model):
    __tablename__ = "student_progress"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    module = db.Column(db.String(100), nullable=False)
    # DSA, Aptitude, Technical, Mock Test

    topic = db.Column(db.String(150), nullable=False)

    questions_attempted = db.Column(db.Integer, default=0)

    questions_solved = db.Column(db.Integer, default=0)

    accuracy = db.Column(db.Float, default=0.0)

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    __table_args__ = (
        db.UniqueConstraint(
            "user_id",
            "module",
            "topic",
            name="unique_student_topic_progress"
        ),
    )

    def __repr__(self):
        return f"<StudentProgress {self.module}: {self.topic}>"
