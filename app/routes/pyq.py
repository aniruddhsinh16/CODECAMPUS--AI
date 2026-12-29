from flask import Blueprint, request
from app.models.pyq import PreviousYearQuestion
from app.models.practice_question import PracticeQuestion

pyq_bp = Blueprint("pyq", __name__, url_prefix="/api/pyq")


@pyq_bp.get("/questions")
def questions():
    search = request.args.get("q", "").strip()[:100]
    subject = request.args.get("subject", "").strip()[:100]
    difficulty = request.args.get("difficulty", "").strip()[:20]
    practice_query = PracticeQuestion.query
    for value, columns in ((search, (PracticeQuestion.title, PracticeQuestion.question,
                                      PracticeQuestion.topic, PracticeQuestion.subject)),
                           (subject, (PracticeQuestion.subject,)),
                           (difficulty, (PracticeQuestion.difficulty,))):
        if value:
            conditions = [column.ilike(f"%{value}%") for column in columns]
            practice_query = practice_query.filter(db_or(*conditions))
    practice_rows = practice_query.order_by(PracticeQuestion.subject.asc(),
                                             PracticeQuestion.id.asc()).limit(200).all()
    questions = [{"id": row.id, "title": row.title, "question": row.question,
                  "topic": row.topic, "subject": row.subject, "difficulty": row.difficulty,
                  "options": row.options, "answer": row.answer,
                  "correct_option": row.correct_option, "explanation": row.explanation,
                  "label": "Practice question", "practice": True}
                 for row in practice_rows]

    # Keep older source entries visible without claiming that their provenance was independently verified.
    legacy_query = PreviousYearQuestion.query
    if search:
        legacy_query = legacy_query.filter(db_or(*[
            column.ilike(f"%{search}%") for column in (PreviousYearQuestion.title,
                PreviousYearQuestion.question, PreviousYearQuestion.subject, PreviousYearQuestion.source_name)
        ]))
    if subject:
        legacy_query = legacy_query.filter(PreviousYearQuestion.subject.ilike(f"%{subject}%"))
    legacy_rows = legacy_query.order_by(PreviousYearQuestion.id.asc()).limit(100).all()
    questions.extend({"id": row.id, "title": row.title, "question": row.question,
                      "topic": row.subject or "General", "subject": row.subject or "Source entry",
                      "difficulty": "", "options": {}, "answer": row.answer or "",
                      "correct_option": "", "explanation": row.explanation or "",
                      "label": f"Source entry · {row.source_name}", "practice": False}
                     for row in legacy_rows)
    return {"questions": questions}


def db_or(*conditions):
    from sqlalchemy import or_
    return or_(*conditions)
