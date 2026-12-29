from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db
from app.models.progress import StudentProgress
from app.models.mock_test import TestAttempt, MockTest
from app.models.snap_practice import SnapPracticeQuestion
from app.services.ai_service import ask_gemini, snap_and_solve, AIServiceError

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")


@ai_bp.post("/snap-solve")
@jwt_required()
def snap_solve():
    image = request.files.get("image")
    doubt = request.form.get("doubt", "")
    language = request.form.get("language", "English")
    if image is None or not image.filename:
        return {"error": "Choose a question image to continue."}, 400
    if not isinstance(doubt, str) or len(doubt) > 2000:
        return {"error": "Doubt must be 2,000 characters or fewer."}, 400
    if language not in {"English", "Hindi", "Gujarati"}:
        return {"error": "Choose English, Hindi, or Gujarati."}, 400
    image_bytes = image.read(8 * 1024 * 1024 + 1)
    if not image_bytes:
        return {"error": "The selected image is empty."}, 400
    if len(image_bytes) > 8 * 1024 * 1024:
        return {"error": "Image upload is too large. Choose an image under 8 MB."}, 413
    mime_type = _image_mime_type(image_bytes)
    if not mime_type:
        return {"error": "Use a PNG, JPEG, or WebP image."}, 415
    try:
        result = snap_and_solve(image_bytes, mime_type, doubt.strip(), language)
    except AIServiceError as exc:
        status = 502 if "response format" in str(exc) or "empty response" in str(exc) else 503
        return {"error": str(exc)}, status
    practice = result["practice_question"]
    record = SnapPracticeQuestion(
        user_id=int(get_jwt_identity()), topic=result["topic"], question=practice["question"],
        options=practice["options"], correct_answer=practice["correct_answer"],
        explanation=practice["explanation"], language=language,
    )
    db.session.add(record)
    db.session.commit()
    return {**result, "practice_id": record.id}


def _image_mime_type(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if len(data) >= 12 and data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    return None


@ai_bp.post("/tutor")
@jwt_required()
def tutor():
    data = request.get_json(silent=True) or {}
    question = data.get("question")
    topic = data.get("topic", "general")
    if not isinstance(question, str) or not question.strip():
        return {"error": "Enter a question to continue."}, 400
    if len(question) > 5000 or not isinstance(topic, str) or len(topic) > 80:
        return {"error": "Question or topic is too long."}, 400
    try:
        answer = ask_gemini(
            f"You are CodeCampus AI, a clear and encouraging placement preparation tutor. "
            f"Focus area: {topic.strip() or 'general'}. Explain accurately and use examples when useful.\n\n"
            f"Student question:\n{question.strip()}"
        )
    except AIServiceError as exc:
        return {"error": str(exc)}, 503
    return {"answer": answer}


@ai_bp.post("/study-plan")
@jwt_required()
def study_plan():
    user_id = int(get_jwt_identity())
    progress = StudentProgress.query.filter_by(user_id=user_id).order_by(
        StudentProgress.accuracy.asc()
    ).limit(12).all()
    attempts = TestAttempt.query.filter_by(user_id=user_id, status="completed").order_by(
        TestAttempt.completed_at.desc()
    ).limit(5).all()
    snapshot = {
        "topic_progress": [{"module": row.module, "topic": row.topic,
                            "attempted": row.questions_attempted, "solved": row.questions_solved,
                            "accuracy_percent": round(row.accuracy or 0, 1)} for row in progress],
        "recent_test_scores": [{"score": row.score, "total_marks": row.total_marks,
                                "percentage": round(row.score / row.total_marks * 100, 1)
                                if row.total_marks else 0} for row in attempts],
    }
    prompt = (
        "Create a practical 7-day placement-preparation study plan for this student using only their data below. "
        "Prioritize topics where their recorded accuracy is lower, balance DSA and aptitude, include one review day, "
        "and keep sessions realistic. If there is no history, make a balanced beginner plan and say it is a starting point. "
        "Use a compact day-by-day format and one short explanation of why. Do not invent scores or history.\n\n"
        f"Student learning data: {snapshot}"
    )
    try:
        answer = ask_gemini(prompt)
    except AIServiceError as exc:
        return {"error": str(exc)}, 503
    return {"study_plan": answer, "based_on": snapshot}


@ai_bp.get("/test-analysis/<int:attempt_id>")
@jwt_required()
def test_analysis(attempt_id):
    attempt = db.session.get(TestAttempt, attempt_id)
    if not attempt or attempt.user_id != int(get_jwt_identity()) or attempt.status != "completed":
        return {"error": "Completed test attempt not found."}, 404
    test = db.session.get(MockTest, attempt.test_id)
    percentage = round(attempt.score / attempt.total_marks * 100, 1) if attempt.total_marks else 0
    prompt = (
        "Give this student concise, encouraging analysis of a completed placement practice test. "
        "Explain what the score means, suggest two concrete next steps, and avoid claiming to know which questions were missed.\n\n"
        f"Test: {test.title if test else 'Practice test'}; category: {test.category if test else 'unspecified'}; "
        f"score: {attempt.score}/{attempt.total_marks} ({percentage}%)."
    )
    try:
        analysis = ask_gemini(prompt)
    except AIServiceError as exc:
        return {"error": str(exc)}, 503
    return {"analysis": analysis, "score": attempt.score,
            "total_marks": attempt.total_marks, "percentage": percentage}
