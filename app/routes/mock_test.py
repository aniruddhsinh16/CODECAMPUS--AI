from datetime import datetime, timezone
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db
from app.models.mock_test import MockTest, MockTestQuestion, TestAttempt

mock_test_bp = Blueprint("mock_test", __name__, url_prefix="/api/mock-tests")


@mock_test_bp.get("")
def tests():
    rows = MockTest.query.order_by(MockTest.id.desc()).limit(100).all()
    return {"tests": [{"id": row.id, "title": row.title, "description": row.description,
                        "category": row.category, "duration_minutes": row.duration_minutes,
                        "total_marks": row.total_marks, "question_count": len(row.questions)} for row in rows]}


@mock_test_bp.get("/<int:test_id>")
def test_detail(test_id):
    test = db.session.get(MockTest, test_id)
    if not test:
        return {"error": "Mock test not found."}, 404
    return {"test": {"id": test.id, "title": test.title, "description": test.description,
                      "category": test.category, "duration_minutes": test.duration_minutes,
                      "total_marks": test.total_marks,
                      "questions": [{"id": q.id, "question": q.question,
                        "options": {"A": q.option_a, "B": q.option_b,
                                    "C": q.option_c, "D": q.option_d}, "marks": q.marks}
                        for q in test.questions]}}


@mock_test_bp.post("/<int:test_id>/submit")
@jwt_required()
def submit(test_id):
    test = db.session.get(MockTest, test_id)
    if not test:
        return {"error": "Mock test not found."}, 404
    data = request.get_json(silent=True) or {}
    answers = data.get("answers")
    if not isinstance(answers, dict):
        return {"error": "Answers must be an object keyed by question ID."}, 400
    questions = {str(q.id): q for q in test.questions}
    if any(str(qid) not in questions or not isinstance(choice, str) for qid, choice in answers.items()):
        return {"error": "One or more submitted answers are invalid."}, 400
    score = sum(q.marks or 1 for qid, q in questions.items()
                if answers.get(qid, "").upper() == (q.correct_answer or "").upper())
    attempt = TestAttempt(user_id=int(get_jwt_identity()), test_id=test.id, score=score,
                          total_marks=test.total_marks, status="completed",
                          completed_at=datetime.now(timezone.utc))
    db.session.add(attempt)
    db.session.commit()
    return {"attempt_id": attempt.id, "score": score, "total_marks": attempt.total_marks,
            "percentage": round(score / attempt.total_marks * 100, 1) if attempt.total_marks else 0}, 201
