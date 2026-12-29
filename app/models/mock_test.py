
from datetime import datetime, timezone
from app.extensions import db


class MockTest(db.Model):
    __tablename__ = "mock_tests"

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(200), nullable=False)

    description = db.Column(db.Text)

    category = db.Column(db.String(100))
    # Aptitude, DSA, Technical, Company

    duration_minutes = db.Column(db.Integer, nullable=False)

    total_marks = db.Column(db.Integer, nullable=False)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    questions = db.relationship(
        "MockTestQuestion",
        backref="mock_test",
        lazy=True,
        cascade="all, delete-orphan"
    )

    attempts = db.relationship(
        "TestAttempt",
        backref="mock_test",
        lazy=True,
        cascade="all, delete-orphan"
    )


class MockTestQuestion(db.Model):
    __tablename__ = "mock_test_questions"

    id = db.Column(db.Integer, primary_key=True)

    test_id = db.Column(
        db.Integer,
        db.ForeignKey("mock_tests.id"),
        nullable=False
    )

    question = db.Column(db.Text, nullable=False)

    option_a = db.Column(db.String(300))
    option_b = db.Column(db.String(300))
    option_c = db.Column(db.String(300))
    option_d = db.Column(db.String(300))

    correct_answer = db.Column(db.String(1))

    marks = db.Column(db.Integer, default=1)

    explanation = db.Column(db.Text)


class TestAttempt(db.Model):
    __tablename__ = "test_attempts"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    test_id = db.Column(
        db.Integer,
        db.ForeignKey("mock_tests.id"),
        nullable=False
    )

    score = db.Column(db.Integer, default=0)

    total_marks = db.Column(db.Integer, nullable=False)

    started_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    completed_at = db.Column(db.DateTime(timezone=True))

    status = db.Column(db.String(20), default="in_progress")

