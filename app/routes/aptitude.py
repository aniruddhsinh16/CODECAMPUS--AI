from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from app.extensions import db
from app.models.aptitude import AptitudeQuestion
from app.routes.dashboard import record_progress

aptitude_bp = Blueprint("aptitude", __name__, url_prefix="/api/aptitude")


@aptitude_bp.get("/questions")
def questions():
    query = AptitudeQuestion.query
    category, difficulty = request.args.get("category", "").strip(), request.args.get("difficulty", "").strip()
    if category:
        query = query.filter(AptitudeQuestion.category.ilike(f"%{category[:100]}%"))
    if difficulty:
        query = query.filter(AptitudeQuestion.difficulty.ilike(difficulty[:20]))
    rows = query.order_by(AptitudeQuestion.id.desc()).limit(100).all()
    return {"questions": [{"id": row.id, "question": row.question, "category": row.category,
                            "difficulty": row.difficulty, "options": {"A": row.option_a,
                            "B": row.option_b, "C": row.option_c, "D": row.option_d}}
                           for row in rows]}


@aptitude_bp.post("/questions/<int:question_id>/answer")
@jwt_required()
def answer(question_id):
    data = request.get_json(silent=True) or {}
    choice = data.get("answer")
    if not isinstance(choice, str) or choice.upper() not in {"A", "B", "C", "D"}:
        return {"error": "Choose A, B, C, or D."}, 400
    row = db.session.get(AptitudeQuestion, question_id)
    if row is None:
        return {"error": "Question not found."}, 404
    correct = choice.upper() == row.correct_answer.upper()
    payload, status = record_progress("Aptitude", row.category, {"solved": correct})
    return {"correct": correct, "correct_answer": row.correct_answer.upper(),
            "explanation": row.explanation, "progress": payload}, status
