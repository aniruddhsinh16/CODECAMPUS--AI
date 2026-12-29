from collections import defaultdict
from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func

from app.extensions import db
from app.models.snap_practice import SnapPracticeQuestion, StudentMistake
from app.services.ai_service import AIServiceError, generate_practice_question

mistakes_bp = Blueprint("mistakes", __name__, url_prefix="/api/mistakes")
LANGUAGES = {"English", "Hindi", "Gujarati"}
CHOICES = {"A", "B", "C", "D"}


@mistakes_bp.post("/report")
@jwt_required()
def report_mistake():
    data = request.get_json(silent=True) or {}
    practice_id, selected = data.get("practice_id"), data.get("selected_answer")
    if type(practice_id) is not int or not isinstance(selected, str) or selected not in CHOICES:
        return {"error": "A valid practice question and answer choice are required."}, 400
    user_id = int(get_jwt_identity())
    practice = SnapPracticeQuestion.query.filter_by(id=practice_id, user_id=user_id).first()
    if practice is None:
        return {"error": "Practice question not found."}, 404
    correct_text = practice.options[practice.correct_answer]
    if selected == practice.correct_answer:
        return {"correct": True, "correct_choice": practice.correct_answer,
                "correct_answer": correct_text,
                "explanation": practice.explanation, "mistake_saved": False}
    prior = StudentMistake.query.filter_by(practice_question_id=practice.id).first()
    if prior is None:
        db.session.add(StudentMistake(
            user_id=user_id, practice_question_id=practice.id, topic=practice.topic,
            question=practice.question, selected_answer=practice.options[selected],
            correct_answer=correct_text,
        ))
        db.session.commit()
    return {"correct": False, "correct_choice": practice.correct_answer,
            "correct_answer": correct_text,
            "explanation": practice.explanation, "mistake_saved": prior is None}


@mistakes_bp.get("/weak-topics")
@jwt_required()
def weak_topics():
    user_id = int(get_jwt_identity())
    aggregates = db.session.query(
        StudentMistake.topic, func.count(StudentMistake.id), func.max(StudentMistake.created_at)
    ).filter_by(user_id=user_id).group_by(StudentMistake.topic).order_by(
        func.count(StudentMistake.id).desc(), StudentMistake.topic.asc()
    ).all()
    recent = StudentMistake.query.filter_by(user_id=user_id).order_by(
        StudentMistake.created_at.desc()
    ).limit(200).all()
    examples = defaultdict(list)
    for mistake in recent:
        if len(examples[mistake.topic]) < 3:
            examples[mistake.topic].append({
                "question": mistake.question,
                "your_answer": mistake.selected_answer,
                "correct_answer": mistake.correct_answer,
                "created_at": mistake.created_at.isoformat(),
            })
    return {"weak_topics": [{"topic": topic, "mistake_count": count,
                             "last_mistake_at": latest.isoformat() if latest else None,
                             "recent_mistakes": examples[topic]}
                            for topic, count, latest in aggregates]}


@mistakes_bp.post("/practise-again")
@jwt_required()
def practise_again():
    data = request.get_json(silent=True) or {}
    topic, language = data.get("topic"), data.get("language", "English")
    if not isinstance(topic, str) or not topic.strip() or len(topic.strip()) > 120:
        return {"error": "Choose a valid weak topic."}, 400
    if language not in LANGUAGES:
        return {"error": "Choose English, Hindi, or Gujarati."}, 400
    user_id = int(get_jwt_identity())
    normalized_topic = topic.strip()
    has_topic = StudentMistake.query.filter_by(user_id=user_id, topic=normalized_topic).first()
    if has_topic is None:
        return {"error": "No mistakes were found for that topic."}, 404
    try:
        generated = generate_practice_question(normalized_topic, language)
    except AIServiceError as exc:
        status = 502 if "response format" in str(exc) or "empty response" in str(exc) else 503
        return {"error": str(exc)}, status
    practice = SnapPracticeQuestion(
        user_id=user_id, topic=normalized_topic, question=generated["question"],
        options=generated["options"], correct_answer=generated["correct_answer"],
        explanation=generated["explanation"], language=language,
    )
    db.session.add(practice)
    db.session.commit()
    return {"practice_id": practice.id, "topic": practice.topic,
            "question": practice.question, "options": practice.options}, 201
