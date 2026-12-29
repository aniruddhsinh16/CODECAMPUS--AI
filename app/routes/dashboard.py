from flask import Blueprint
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db
from app.models.progress import StudentProgress
from app.models.mock_test import TestAttempt
from app.models.snap_practice import StudentMistake

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


def record_progress(module, topic, data):
    from flask_jwt_extended import get_jwt_identity
    solved = data.get("solved")
    if not isinstance(solved, bool):
        return {"error": "Solved must be true or false."}, 400
    user_id = int(get_jwt_identity())
    row = StudentProgress.query.filter_by(user_id=user_id, module=module, topic=topic).first()
    if row is None:
        row = StudentProgress(user_id=user_id, module=module, topic=topic,
                              questions_attempted=0, questions_solved=0)
        db.session.add(row)
    row.questions_attempted = (row.questions_attempted or 0) + 1
    row.questions_solved = (row.questions_solved or 0) + int(solved)
    row.accuracy = row.questions_solved / row.questions_attempted * 100
    db.session.commit()
    return {"message": "Progress saved.", "accuracy": round(row.accuracy, 1)}, 201


@dashboard_bp.get("")
@jwt_required()
def dashboard():
    user_id = int(get_jwt_identity())
    progress = StudentProgress.query.filter_by(user_id=user_id).order_by(
        StudentProgress.updated_at.desc()
    ).all()
    attempts = TestAttempt.query.filter_by(user_id=user_id, status="completed").order_by(
        TestAttempt.completed_at.desc()
    ).limit(5).all()
    attempted = sum(row.questions_attempted or 0 for row in progress)
    solved = sum(row.questions_solved or 0 for row in progress)
    accuracy = round((solved / attempted * 100), 1) if attempted else 0
    module_progress = {}
    for module in ("DSA", "Aptitude"):
        rows = [row for row in progress if (row.module or "").strip().casefold() == module.casefold()]
        module_attempted = sum(row.questions_attempted or 0 for row in rows)
        module_solved = sum(row.questions_solved or 0 for row in rows)
        module_progress[module.lower()] = {
            "has_data": bool(rows), "attempted": module_attempted, "solved": module_solved,
            "accuracy": round(module_solved / module_attempted * 100, 1) if module_attempted else 0,
        }

    mistakes = StudentMistake.query.filter_by(user_id=user_id).order_by(
        StudentMistake.created_at.desc()
    ).all()
    grouped_mistakes = {}
    for mistake in mistakes:
        group = grouped_mistakes.setdefault(mistake.topic, {"topic": mistake.topic, "mistake_count": 0,
                                                            "recent_mistakes": []})
        group["mistake_count"] += 1
        if len(group["recent_mistakes"]) < 3:
            group["recent_mistakes"].append({"question": mistake.question,
                                             "your_answer": mistake.selected_answer,
                                             "correct_answer": mistake.correct_answer})
    weak_topics = sorted(grouped_mistakes.values(), key=lambda row: (-row["mistake_count"], row["topic"].casefold()))

    activities = []
    def add_activity(when, title, detail):
        if when:
            activities.append({"at": when, "title": title, "detail": detail})

    for row in progress:
        add_activity(row.updated_at, f"Practised {row.topic}",
                     f"{row.module} · {row.questions_solved or 0}/{row.questions_attempted or 0} solved")
    for row in attempts:
        add_activity(row.completed_at, "Completed a mock test", f"Score: {row.score or 0}/{row.total_marks}")
    for row in mistakes:
        add_activity(row.created_at, f"Reviewed {row.topic}", "A practice mistake was saved")
    activities.sort(key=lambda item: item["at"].timestamp(), reverse=True)
    recent_activities = [{"title": item["title"], "detail": item["detail"], "at": item["at"].isoformat()}
                         for item in activities[:5]]
    return {
        "summary": {"questions_attempted": attempted, "questions_solved": solved,
                    "accuracy": accuracy, "completed_tests": TestAttempt.query.filter_by(
                        user_id=user_id, status="completed").count()},
        "progress": [{"module": row.module, "topic": row.topic,
                      "attempted": row.questions_attempted, "solved": row.questions_solved,
                      "accuracy": row.accuracy, "updated_at": row.updated_at.isoformat()}
                     for row in progress],
        "recent_tests": [{"id": row.id, "test_id": row.test_id, "score": row.score,
                          "total_marks": row.total_marks,
                          "completed_at": row.completed_at.isoformat() if row.completed_at else None}
                         for row in attempts],
        "module_progress": module_progress,
        "weak_topics": weak_topics,
        "recent_activities": recent_activities,
    }


@dashboard_bp.post("/progress")
@jwt_required()
def update_progress():
    from flask import request
    data = request.get_json(silent=True) or {}
    module, topic = data.get("module"), data.get("topic")
    if not isinstance(module, str) or not module.strip() or len(module) > 100:
        return {"error": "A valid module is required."}, 400
    if not isinstance(topic, str) or not topic.strip() or len(topic) > 150:
        return {"error": "A valid topic is required."}, 400
    return record_progress(module.strip(), topic.strip(), data)
