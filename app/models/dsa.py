
from datetime import datetime, timezone
from app.extensions import db


class DSAQuestion(db.Model):
    __tablename__ = "dsa_questions"

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(200), nullable=False)

    description = db.Column(db.Text, nullable=False)

    topic = db.Column(db.String(100), nullable=False)

    difficulty = db.Column(db.String(20), nullable=False)

    example_input = db.Column(db.Text)

    example_output = db.Column(db.Text)

    constraints = db.Column(db.Text)

    solution = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    def __repr__(self):
        return f"<DSAQuestion {self.title}>"
