
from datetime import datetime, timezone
from app.extensions import db


class PreviousYearQuestion(db.Model):
    __tablename__ = "previous_year_questions"

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(200), nullable=False)

    question = db.Column(db.Text, nullable=False)

    source_type = db.Column(db.String(50), nullable=False)
    # University or Company

    source_name = db.Column(db.String(150), nullable=False)
    # Example: Parul University, TCS, Infosys

    subject = db.Column(db.String(100))

    year = db.Column(db.Integer)

    question_type = db.Column(db.String(50))
    # MCQ, Coding, Theory

    answer = db.Column(db.Text)

    explanation = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    def __repr__(self):
        return f"<PreviousYearQuestion {self.title}>"
