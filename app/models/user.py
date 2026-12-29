
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)

    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False,
        index=True
    )

    password_hash = db.Column(db.String(256), nullable=False)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    progress_records = db.relationship(
        "StudentProgress", backref="student", lazy=True, cascade="all, delete-orphan"
    )
    test_attempts = db.relationship(
        "TestAttempt", backref="student", lazy=True, cascade="all, delete-orphan"
    )
    snap_practice_questions = db.relationship(
        "SnapPracticeQuestion", backref="student", lazy=True, cascade="all, delete-orphan"
    )
    mistakes = db.relationship(
        "StudentMistake", backref="student", lazy=True, cascade="all, delete-orphan"
    )
    password_reset_tokens = db.relationship(
        "PasswordResetToken", backref="student", lazy=True, cascade="all, delete-orphan"
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.email}>"
