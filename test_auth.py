"""Isolated authentication and API smoke tests; never touches the app database."""
import unittest
from io import BytesIO
import json
import hashlib
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse, parse_qs
from unittest.mock import patch

from app import create_app
from app.extensions import db
from app import models  # noqa: F401, register all SQLAlchemy models
from app.models import (AptitudeQuestion, DSAQuestion, MockTest, MockTestQuestion,
                        PasswordResetToken, ContactMessage, PracticeQuestion)
from app.services.seed_library import seed_library_content
from app.services.ai_service import (AIServiceError, MODEL_NAME, _validate_snap_result,
                                     snap_and_solve, generate_practice_question,
                                     _safe_provider_error, _generate_content)


class ApplicationAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SECRET_KEY": "isolated-test-secret-key-at-least-32-bytes",
            "JWT_SECRET_KEY": "isolated-jwt-test-secret-at-least-32-bytes",
        })
        with cls.app.app_context():
            db.create_all()

    def setUp(self):
        self.client = self.app.test_client()

    def test_registration_login_and_protected_profile(self):
        response = self.client.post("/api/auth/register", json={
            "name": "Test Student", "email": "test@example.com", "password": "Test@12345",
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.client.get("/api/auth/profile").status_code, 401)
        login = self.client.post("/api/auth/login", json={
            "email": "test@example.com", "password": "Test@12345",
        })
        self.assertEqual(login.status_code, 200)
        token = login.get_json()["access_token"]
        profile = self.client.get("/api/auth/profile", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.get_json()["user"]["email"], "test@example.com")
        self.assertEqual(self.client.patch("/api/auth/profile", json={"name": "Updated Student"},
            headers={"Authorization": f"Bearer {token}"}).status_code, 200)
        updated = self.client.get("/api/auth/profile", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(updated.get_json()["user"]["name"], "Updated Student")
        self.assertEqual(self.client.patch("/api/auth/profile", json={"name": " "},
            headers={"Authorization": f"Bearer {token}"}).status_code, 400)

    def test_input_validation_and_homepage(self):
        home = self.client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn(b"Learn Smart. Practice Better.", home.data)
        self.assertIn(b"Get Placement Ready.", home.data)
        self.assertIn(b"brand-mark.svg", home.data)
        self.assertIn(b"Snap. Learn. Practise.", home.data)
        self.assertEqual(self.client.get("/login").status_code, 200)
        for page in ("about", "help", "contact", "privacy"):
            response = self.client.get(f"/{page}")
            self.assertEqual(response.status_code, 200, page)
            for target in (b"/about", b"/help", b"/contact", b"/privacy"):
                self.assertIn(target, response.data)
        privacy = self.client.get("/privacy").get_data(as_text=True)
        self.assertIn("does not save the uploaded photo", privacy)
        self.assertIn("Google", privacy)
        self.assertEqual(self.client.get("/forgot-password").status_code, 200)
        self.assertEqual(self.client.get("/reset-password").status_code, 200)
        favicon = self.client.get("/static/brand-mark.svg")
        self.assertEqual(favicon.status_code, 200)
        self.assertIn(b"<svg", favicon.data)
        favicon.close()
        self.assertEqual(self.client.post("/api/auth/register", json={
            "name": "", "email": "bad", "password": "short",
        }).status_code, 400)
        self.assertEqual(self.client.post("/api/auth/login", json={
            "email": "missing@example.com", "password": "wrongpassword",
        }).status_code, 401)

    def test_public_contact_form_validates_saves_and_limits_repeats(self):
        invalid = self.client.post("/api/contact", json={
            "name": "Student", "email": "not-an-email", "subject": "Question", "message": "A long enough message.",
        })
        self.assertEqual(invalid.status_code, 400)
        payload = {"name": "Contact Student", "email": "contact@example.com",
                   "subject": "App help", "message": "Please help me find the DSA practice page."}
        saved = self.client.post("/api/contact", json=payload)
        self.assertEqual(saved.status_code, 201)
        self.assertIn("saved", saved.get_json()["message"].lower())
        repeated = self.client.post("/api/contact", json=payload)
        self.assertEqual(repeated.status_code, 429)
        with self.app.app_context():
            record = ContactMessage.query.filter_by(email=payload["email"]).one()
            self.assertEqual(record.name, payload["name"])
            self.assertEqual(record.subject, payload["subject"])
            self.assertEqual(record.message, payload["message"])

    def test_question_and_company_seeds_are_idempotent_and_render_as_practice(self):
        with self.app.app_context():
            first = seed_library_content()
            second = seed_library_content()
            self.assertEqual(first, {"practice_questions": 20, "companies": 5, "company_questions": 10})
            self.assertEqual(second, {"practice_questions": 0, "companies": 0, "company_questions": 0})
            self.assertEqual(PracticeQuestion.query.count(), 20)
        library = self.client.get("/api/pyq/questions").get_json()["questions"]
        self.assertEqual(sum(question["practice"] for question in library), 20)
        self.assertTrue(all(question["label"] == "Practice question"
                            for question in library if question["practice"]))
        self.assertEqual({question["subject"] for question in library if question["practice"]},
                         {"DSA", "Aptitude", "DBMS", "Operating Systems", "Computer Networks", "OOP"})
        self.assertEqual(len(self.client.get("/api/pyq/questions?subject=DBMS").get_json()["questions"]), 3)
        self.assertEqual(len(self.client.get("/api/pyq/questions?difficulty=Medium").get_json()["questions"]), 6)
        self.assertEqual(len(self.client.get("/api/pyq/questions?q=binary").get_json()["questions"]), 1)
        companies = self.client.get("/api/companies").get_json()["companies"]
        self.assertEqual({company["name"] for company in companies},
                         {"TCS", "Infosys", "Wipro", "Accenture", "Cognizant"})
        tcs = next(company for company in companies if company["name"] == "TCS")
        guide = self.client.get(f"/api/companies/{tcs['id']}/questions").get_json()
        self.assertEqual(guide["guide_notice"], "General preparation guide, not an official company paper")
        self.assertEqual(len(guide["questions"]), 2)
        self.assertTrue(guide["official_website"].startswith("https://www.tcs.com/"))
        self.assertTrue(guide["topics"])
        self.assertTrue(guide["checklist"])

    def test_practice_and_mock_test_apis_update_dashboard(self):
        with self.app.app_context():
            aptitude = AptitudeQuestion(question="2+2?", category="Math", difficulty="Easy",
                option_a="3", option_b="4", option_c="5", option_d="6", correct_answer="B")
            dsa = DSAQuestion(title="Pair sum", description="Find a pair.", topic="Arrays", difficulty="Easy")
            test = MockTest(title="Basics", duration_minutes=5, total_marks=2)
            test.questions.append(MockTestQuestion(question="1+1?", option_a="1", option_b="2",
                                                    correct_answer="B", marks=2))
            db.session.add_all([aptitude, dsa, test])
            db.session.commit()
            aptitude_id, dsa_id, test_id = aptitude.id, dsa.id, test.id
            mock_question_id = test.questions[0].id
        registered = self.client.post("/api/auth/register", json={
            "name": "Practice Student", "email": "practice@example.com", "password": "Practice@123",
        })
        self.assertEqual(registered.status_code, 201)
        login = self.client.post("/api/auth/login", json={
            "email": "practice@example.com", "password": "Practice@123",
        }).get_json()
        headers = {"Authorization": f"Bearer {login['access_token']}"}
        self.assertEqual(len(self.client.get("/api/dsa/questions").get_json()["questions"]), 1)
        self.assertEqual(self.client.post(f"/api/dsa/questions/{dsa_id}/progress",
            json={"solved": True}, headers=headers).status_code, 201)
        self.assertEqual(self.client.post(f"/api/aptitude/questions/{aptitude_id}/answer",
            json={"answer": "B"}, headers=headers).get_json()["correct"], True)
        result = self.client.post(f"/api/mock-tests/{test_id}/submit",
            json={"answers": {str(mock_question_id): "B"}}, headers=headers)
        self.assertEqual(result.status_code, 201)
        with patch("app.routes.ai.ask_gemini", return_value="Review the concepts you found difficult."):
            analysis = self.client.get(f"/api/ai/test-analysis/{result.get_json()['attempt_id']}", headers=headers)
            self.assertEqual(analysis.status_code, 200)
            self.assertEqual(analysis.get_json()["percentage"], 100.0)
        summary = self.client.get("/api/dashboard", headers=headers).get_json()["summary"]
        self.assertEqual(summary["questions_solved"], 2)
        self.assertEqual(summary["completed_tests"], 1)
        dashboard = self.client.get("/api/dashboard", headers=headers).get_json()
        self.assertTrue(dashboard["module_progress"]["dsa"]["has_data"])
        self.assertTrue(dashboard["module_progress"]["aptitude"]["has_data"])
        self.assertLessEqual(len(dashboard["recent_activities"]), 5)

    def test_ai_tutor_is_protected_and_uses_configured_service(self):
        self.assertEqual(self.client.post("/api/ai/tutor", json={"question": "Explain arrays"}).status_code, 401)
        with patch("app.routes.ai.ask_gemini", return_value="An array stores ordered values.") as tutor:
            registered = self.client.post("/api/auth/register", json={
                "name": "Tutor Student", "email": "tutor@example.com", "password": "Tutor@12345",
            })
            self.assertEqual(registered.status_code, 201)
            login = self.client.post("/api/auth/login", json={
                "email": "tutor@example.com", "password": "Tutor@12345",
            }).get_json()
            response = self.client.post("/api/ai/tutor", json={"question": "Explain arrays"},
                headers={"Authorization": f"Bearer {login['access_token']}"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["answer"], "An array stores ordered values.")
            progress = self.client.post("/api/dashboard/progress", json={
                "module": "DSA", "topic": "Arrays", "solved": False,
            }, headers={"Authorization": f"Bearer {login['access_token']}"})
            self.assertEqual(progress.status_code, 201)
            plan = self.client.post("/api/ai/study-plan", json={},
                headers={"Authorization": f"Bearer {login['access_token']}"})
            self.assertEqual(plan.status_code, 200)
            self.assertEqual(plan.get_json()["study_plan"], "An array stores ordered values.")
            self.assertEqual(plan.get_json()["based_on"]["topic_progress"][0]["topic"], "Arrays")
            self.assertEqual(self.client.get("/api/ai/test-analysis/9999",
                headers={"Authorization": f"Bearer {login['access_token']}"}).status_code, 404)
            self.assertEqual(tutor.call_count, 2)

    def test_snap_solve_validates_upload_and_ai_result(self):
        self.assertEqual(self.client.post("/api/ai/snap-solve").status_code, 401)
        self.client.post("/api/auth/register", json={
            "name": "Snap Student", "email": "snap@example.com", "password": "Snap@12345",
        })
        login = self.client.post("/api/auth/login", json={
            "email": "snap@example.com", "password": "Snap@12345",
        }).get_json()
        headers = {"Authorization": f"Bearer {login['access_token']}"}
        invalid = self.client.post("/api/ai/snap-solve", data={
            "image": (BytesIO(b"not an image"), "question.png"),
        }, headers=headers, content_type="multipart/form-data")
        self.assertEqual(invalid.status_code, 415)
        result = {"topic": "Algebra", "hint": "Isolate the variable.",
                  "solution_steps": ["Subtract 2.", "Divide by 3."],
                  "practice_question": {"question": "Solve 3x+2=11.",
                      "options": {"A": "2", "B": "3", "C": "4", "D": "5"},
                      "correct_answer": "B", "explanation": "3x=9, so x=3."}}
        with patch("app.routes.ai.snap_and_solve", return_value=result) as solve:
            response = self.client.post("/api/ai/snap-solve", data={
                "image": (BytesIO(b"\x89PNG\r\n\x1a\nimage-data"), "question.png"),
                "doubt": "How do I start?",
            }, headers=headers, content_type="multipart/form-data")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["topic"], "Algebra")
            practice_id = response.get_json()["practice_id"]
            self.assertEqual(solve.call_args.args[1], "image/png")
            self.assertEqual(solve.call_args.args[2], "How do I start?")
            self.assertEqual(solve.call_args.args[3], "English")
            for language in ("Hindi", "Gujarati"):
                translated = self.client.post("/api/ai/snap-solve", data={
                    "image": (BytesIO(b"\x89PNG\r\n\x1a\nimage-data"), "question.png"),
                    "language": language,
                }, headers=headers, content_type="multipart/form-data")
                self.assertEqual(translated.status_code, 200)
                self.assertEqual(solve.call_args.args[3], language)
            invalid_language = self.client.post("/api/ai/snap-solve", data={
                "image": (BytesIO(b"\x89PNG\r\n\x1a\nimage-data"), "question.png"),
                "language": "French",
            }, headers=headers, content_type="multipart/form-data")
            self.assertEqual(invalid_language.status_code, 400)
        missed = self.client.post("/api/mistakes/report", json={
            "practice_id": practice_id, "selected_answer": "A",
        }, headers=headers)
        self.assertEqual(missed.status_code, 200)
        self.assertTrue(missed.get_json()["mistake_saved"])
        self.assertEqual(missed.get_json()["correct_answer"], "3")
        repeated = self.client.post("/api/mistakes/report", json={
            "practice_id": practice_id, "selected_answer": "A",
        }, headers=headers)
        self.assertFalse(repeated.get_json()["mistake_saved"])
        correct = self.client.post("/api/mistakes/report", json={
            "practice_id": practice_id, "selected_answer": "B",
        }, headers=headers)
        self.assertTrue(correct.get_json()["correct"])
        weak = self.client.get("/api/mistakes/weak-topics", headers=headers).get_json()["weak_topics"]
        self.assertEqual(weak[0]["topic"], "Algebra")
        self.assertEqual(weak[0]["mistake_count"], 1)
        self.assertEqual(weak[0]["recent_mistakes"][0]["your_answer"], "2")
        profile_dashboard = self.client.get("/api/dashboard", headers=headers).get_json()
        self.assertEqual(profile_dashboard["weak_topics"][0]["topic"], "Algebra")
        self.assertEqual(profile_dashboard["weak_topics"][0]["mistake_count"], 1)
        self.client.post("/api/auth/register", json={
            "name": "Other Student", "email": "other-snap@example.com", "password": "Other@12345",
        })
        other_login = self.client.post("/api/auth/login", json={
            "email": "other-snap@example.com", "password": "Other@12345",
        }).get_json()
        other_headers = {"Authorization": f"Bearer {other_login['access_token']}"}
        self.assertEqual(self.client.get("/api/mistakes/weak-topics", headers=other_headers).get_json()["weak_topics"], [])
        self.assertEqual(self.client.post("/api/mistakes/report", json={
            "practice_id": practice_id, "selected_answer": "A",
        }, headers=other_headers).status_code, 404)
        generated = {"question": "What is 5+2?", "options": {"A": "6", "B": "7", "C": "8", "D": "9"},
                     "correct_answer": "B", "explanation": "Five plus two is seven."}
        with patch("app.routes.mistakes.generate_practice_question", return_value=generated) as make_question:
            fresh = self.client.post("/api/mistakes/practise-again", json={
                "topic": "Algebra", "language": "Gujarati",
            }, headers=headers)
            self.assertEqual(fresh.status_code, 201)
            self.assertEqual(fresh.get_json()["question"], "What is 5+2?")
            make_question.assert_called_once_with("Algebra", "Gujarati")
        with self.assertRaises(AIServiceError):
            _validate_snap_result({"topic": "invalid"})

    def test_gemma_snap_requests_json_and_attaches_image(self):
        generated = {"topic": "Arrays", "hint": "Track values.", "solution_steps": ["Use a set."],
                     "practice_question": {"question": "Pick one.",
                         "options": {"A": "One", "B": "Two", "C": "Three", "D": "Four"},
                         "correct_answer": "A", "explanation": "One is correct."}}
        response = type("Response", (), {"text": json.dumps(generated)})()
        models = type("Models", (), {"generate_content": lambda self, **kwargs: response})()
        client = type("Client", (), {"models": models})()
        with patch("app.services.ai_service._client", return_value=client):
            result = snap_and_solve(b"image-bytes", "image/png", "Explain the first step", "Hindi")
        self.assertEqual(result["topic"], "Arrays")
        # Exercise the actual SDK request builder with a capturing model stub.
        captured = {}
        def capture(**kwargs):
            captured.update(kwargs)
            return response
        models.generate_content = capture
        with patch("app.services.ai_service._client", return_value=client):
            snap_and_solve(b"image-bytes", "image/png", "", "Gujarati")
        self.assertEqual(captured["model"], MODEL_NAME)
        self.assertEqual(captured["config"].response_mime_type, "application/json")
        self.assertIn("Gujarati", captured["contents"][0])
        self.assertIn("English", captured["contents"][0])
        self.assertEqual(captured["contents"][1].inline_data.mime_type, "image/png")
        practice_response = type("Response", (), {"text": json.dumps(generated["practice_question"])})()
        practice_models = type("Models", (), {
            "generate_content": lambda self, **kwargs: practice_response,
        })()
        practice_client = type("Client", (), {"models": practice_models})()
        with patch("app.services.ai_service._client", return_value=practice_client):
            self.assertEqual(generate_practice_question("Arrays", "Hindi")["question"],
                             generated["practice_question"]["question"])

    def test_provider_diagnostics_redact_configured_key(self):
        secret = "test-only-secret-not-a-real-key"
        with patch.dict("os.environ", {"GEMINI_API_KEY": secret}):
            with self.assertLogs("codecampus.ai", level="ERROR") as captured:
                _safe_provider_error(RuntimeError(f"request failed with key {secret}"))
        logged = " ".join(captured.output)
        self.assertIn("RuntimeError", logged)
        self.assertIn("request failed", logged)
        self.assertNotIn(secret, logged)
        self.assertIn("[REDACTED]", logged)

    def test_gemma_transient_errors_retry_twice_then_succeed(self):
        calls = {"count": 0}
        class ServiceBusy(Exception):
            status_code = 503
        def generate(**kwargs):
            calls["count"] += 1
            if calls["count"] < 3:
                raise ServiceBusy("temporarily busy")
            return "response"
        client = type("Client", (), {"models": type("Models", (), {"generate_content": staticmethod(generate)})()})()
        with patch("app.services.ai_service._client", return_value=client), \
             patch("app.services.ai_service.time.sleep") as delay:
            response = _generate_content(contents="hello")
        self.assertEqual(response, "response")
        self.assertEqual(calls["count"], 3)
        self.assertEqual(delay.call_count, 2)

    def test_password_reset_is_private_hashed_expiring_and_single_use(self):
        self.assertEqual(self.client.get("/forgot-password").status_code, 200)
        self.assertEqual(self.client.get("/reset-password").status_code, 200)
        self.client.post("/api/auth/register", json={
            "name": "Reset Student", "email": "reset@example.com", "password": "OldPass@123",
        })
        with patch("builtins.print") as debug_print:
            known = self.client.post("/api/auth/password-reset/request", json={"email": "reset@example.com"})
            unknown = self.client.post("/api/auth/password-reset/request", json={"email": "nobody@example.com"})
            debug_print.assert_not_called()
        self.assertEqual(known.status_code, 200)
        self.assertEqual(known.get_json(), unknown.get_json())
        self.assertNotIn("token", known.get_json())
        self.app.config["DEBUG"] = True
        try:
            with patch("builtins.print") as debug_print:
                debug_request = self.client.post("/api/auth/password-reset/request",
                    json={"email": "reset@example.com"})
                debug_print.assert_called_once()
                link = debug_print.call_args.args[0].split(": ", 1)[1]
        finally:
            self.app.config["DEBUG"] = False
        self.assertEqual(debug_request.get_json(), known.get_json())
        raw_token = parse_qs(urlparse(link).query)["token"][0]
        with self.app.app_context():
            stored = PasswordResetToken.query.filter_by(
                token_hash=hashlib.sha256(raw_token.encode()).hexdigest()
            ).first()
            self.assertIsNotNone(stored)
            self.assertNotEqual(stored.token_hash, raw_token)
            stored_expiry = stored.expires_at.replace(tzinfo=timezone.utc)
            self.assertGreater(stored_expiry, datetime.now(timezone.utc))
        changed = self.client.post("/api/auth/password-reset/confirm", json={
            "token": raw_token, "password": "NewPass@456",
        })
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(self.client.post("/api/auth/password-reset/confirm", json={
            "token": raw_token, "password": "AgainPass@456",
        }).status_code, 400)
        login = self.client.post("/api/auth/login", json={
            "email": "reset@example.com", "password": "NewPass@456",
        })
        self.assertEqual(login.status_code, 200)
        with self.app.app_context():
            expired = PasswordResetToken(user_id=login.get_json()["user"]["id"],
                token_hash=hashlib.sha256(b"expired-token").hexdigest(),
                expires_at=datetime.now(timezone.utc)-timedelta(seconds=1))
            db.session.add(expired)
            db.session.commit()
        self.assertEqual(self.client.post("/api/auth/password-reset/confirm", json={
            "token": "expired-token", "password": "ExpiredPass@123",
        }).status_code, 400)


if __name__ == "__main__":
    unittest.main()
