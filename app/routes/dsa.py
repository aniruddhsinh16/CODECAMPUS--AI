from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from app.extensions import db
from app.models.dsa import DSAQuestion
from app.routes.dashboard import record_progress

dsa_bp = Blueprint("dsa", __name__, url_prefix="/api/dsa")


@dsa_bp.get("/questions")
def questions():
    query = DSAQuestion.query
    topic = request.args.get("topic", "").strip()
    difficulty = request.args.get("difficulty", "").strip()
    if topic:
        query = query.filter(DSAQuestion.topic.ilike(f"%{topic[:100]}%"))
    if difficulty:
        query = query.filter(DSAQuestion.difficulty.ilike(difficulty[:20]))
    rows = query.order_by(DSAQuestion.id.desc()).limit(100).all()
    return {"questions": [{"id": row.id, "title": row.title, "description": row.description,
                            "topic": row.topic, "difficulty": row.difficulty,
                            "example_input": row.example_input, "example_output": row.example_output,
                            "constraints": row.constraints} for row in rows]}


@dsa_bp.post("/questions/<int:question_id>/progress")
@jwt_required()
def progress(question_id):
    row = db.session.get(DSAQuestion, question_id)
    if row is None:
        return {"error": "Question not found."}, 404
    return record_progress("DSA", row.topic, request.get_json(silent=True) or {})
