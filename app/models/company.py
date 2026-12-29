
from datetime import datetime, timezone
from app.extensions import db


class Company(db.Model):
    __tablename__ = "companies"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(150), unique=True, nullable=False)

    industry = db.Column(db.String(100))

    description = db.Column(db.Text)

    eligibility_criteria = db.Column(db.Text)

    official_website = db.Column(db.String(300))

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    questions = db.relationship(
        "CompanyQuestion",
        backref="company",
        lazy=True,
        cascade="all, delete-orphan"
    )


class CompanyQuestion(db.Model):
    __tablename__ = "company_questions"

    id = db.Column(db.Integer, primary_key=True)

    company_id = db.Column(
        db.Integer,
        db.ForeignKey("companies.id"),
        nullable=False
    )

    question = db.Column(db.Text, nullable=False)

    category = db.Column(db.String(100))
    # DSA, Aptitude, Technical, HR

    difficulty = db.Column(db.String(20))

    answer = db.Column(db.Text)

    explanation = db.Column(db.Text)

    question_source = db.Column(db.String(50), default="Practice")
    # Previous Year or Practice

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
