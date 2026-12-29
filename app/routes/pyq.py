from flask import Blueprint, request
from app.models.pyq import PreviousYearQuestion

pyq_bp = Blueprint("pyq", __name__, url_prefix="/api/pyq")


@pyq_bp.get("/questions")
def questions():
    query = PreviousYearQuestion.query
    for key, column in (("source", PreviousYearQuestion.source_name), ("subject", PreviousYearQuestion.subject)):
        value = request.args.get(key, "").strip()
        if value:
            query = query.filter(column.ilike(f"%{value[:100]}%"))
    rows = query.order_by(PreviousYearQuestion.year.desc(), PreviousYearQuestion.id.desc()).limit(100).all()
    return {"questions": [{"id": row.id, "title": row.title, "question": row.question,
                            "source_type": row.source_type, "source_name": row.source_name,
                            "subject": row.subject, "year": row.year,
                            "question_type": row.question_type, "answer": row.answer,
                            "explanation": row.explanation} for row in rows]}
