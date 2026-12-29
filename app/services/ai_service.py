import json
import logging
import os
import re
from functools import lru_cache
from urllib.parse import quote, quote_plus
from dotenv import load_dotenv
from google import genai
from google.genai import types

MODEL_NAME = "gemma-4-26b-a4b-it"
logger = logging.getLogger("codecampus.ai")
load_dotenv()


class AIServiceError(Exception):
    """Safe, user-facing AI provider error."""


@lru_cache(maxsize=1)
def _client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise AIServiceError("AI tutoring is unavailable: GEMINI_API_KEY is not configured.")
    return genai.Client(api_key=api_key)


def ask_gemini(prompt):
    try:
        response = _client().models.generate_content(model=MODEL_NAME, contents=prompt)
        answer = getattr(response, "text", None)
        if not answer:
            raise AIServiceError("The AI returned an empty response. Please try again.")
        return answer
    except AIServiceError:
        raise
    except Exception as exc:
        raise _safe_provider_error(exc) from exc


def snap_and_solve(image_bytes, mime_type, doubt="", language="English"):
    prompt = f"""You are a careful placement-preparation tutor. Read the uploaded question image and return one JSON object only, with exactly this shape:
{{"topic":"short topic","hint":"one useful hint, not the full answer","solution_steps":["step 1","step 2"],"practice_question":{{"question":"one new similar multiple-choice question","options":{{"A":"...","B":"...","C":"...","D":"..."}},"correct_answer":"A","explanation":"brief explanation"}}}}
Write the topic, hint, solution steps, practice question, answer options, and explanation in {language}. Keep code, identifiers, and code snippets in English without translating them. If the image is unclear, use a localized equivalent of "Unclear image" and make the hint explain what is unreadable; do not invent the source question. Create the practice question only from readable subject matter. Student doubt: {doubt or 'None provided'}"""
    try:
        image_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
        response = _client().models.generate_content(
            model=MODEL_NAME,
            contents=[prompt, image_part],
            config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2),
        )
        raw = getattr(response, "text", None)
        if not isinstance(raw, str) or not raw.strip():
            raise AIServiceError("The AI returned an empty response. Please try another image.")
        try:
            result = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise AIServiceError("The AI response format was invalid. Please try again.") from exc
        _validate_snap_result(result)
        return result
    except AIServiceError:
        raise
    except Exception as exc:
        raise _safe_provider_error(exc) from exc


def generate_practice_question(topic, language="English"):
    prompt = f"""Create one fresh multiple-choice practice question about {topic} for a placement-preparation student. Return one JSON object only with exactly this shape:
{{"question":"question text","options":{{"A":"...","B":"...","C":"...","D":"..."}},"correct_answer":"A","explanation":"brief explanation"}}
Write all prose in {language}. Keep any code, identifiers, and code snippets in English. Make exactly one option correct and ensure the explanation supports it."""
    try:
        response = _client().models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.3),
        )
        raw = getattr(response, "text", None)
        if not isinstance(raw, str) or not raw.strip():
            raise AIServiceError("The AI returned an empty response. Please try again.")
        try:
            result = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise AIServiceError("The AI response format was invalid. Please try again.") from exc
        _validate_practice_question(result)
        return result
    except AIServiceError:
        raise
    except Exception as exc:
        raise _safe_provider_error(exc) from exc


def _validate_snap_result(result):
    if not isinstance(result, dict):
        raise AIServiceError("The AI response format was invalid. Please try again.")
    topic, hint, steps = result.get("topic"), result.get("hint"), result.get("solution_steps")
    practice = result.get("practice_question")
    if (not isinstance(topic, str) or not topic.strip() or len(topic) > 120
            or not isinstance(hint, str) or not hint.strip() or len(hint) > 4000
            or not isinstance(steps, list) or not 1 <= len(steps) <= 20
            or any(not isinstance(step, str) or not step.strip() or len(step) > 2000 for step in steps)
            or not isinstance(practice, dict)):
        raise AIServiceError("The AI response format was invalid. Please try again.")
    _validate_practice_question(practice)


def _validate_practice_question(practice):
    if not isinstance(practice, dict):
        raise AIServiceError("The AI response format was invalid. Please try again.")
    question, options, correct, explanation = (practice.get("question"), practice.get("options"),
                                               practice.get("correct_answer"), practice.get("explanation"))
    if (not isinstance(question, str) or not question.strip() or len(question) > 3000
            or not isinstance(options, dict) or set(options) != {"A", "B", "C", "D"}
            or any(not isinstance(value, str) or not value.strip() or len(value) > 1000
                   for value in options.values())
            or not isinstance(correct, str) or correct not in {"A", "B", "C", "D"}
            or not isinstance(explanation, str) or not explanation.strip() or len(explanation) > 3000):
        raise AIServiceError("The AI response format was invalid. Please try again.")


def _safe_provider_error(exc):
    details = str(exc)
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        for candidate in {api_key, quote(api_key, safe=""), quote_plus(api_key)}:
            details = details.replace(candidate, "[REDACTED]")
    details = re.sub(r"(?i)([?&](?:key|api_key)=)[^&\s]+", r"\1[REDACTED]", details)
    details = re.sub(r"(?i)(x-goog-api-key[\s:=]+)[^\s,;]+", r"\1[REDACTED]", details)
    logger.error("Gemma request failed (%s): %s", type(exc).__name__, details)
    name = exc.__class__.__name__.lower()
    status = getattr(exc, "status_code", None)
    if status in (401, 403) or "auth" in name or "permission" in name:
        message = "AI access was rejected. Check the configured Google API key and model access."
    elif status == 404:
        message = "The configured AI model is unavailable to this account."
    elif status == 429 or "rate" in name or "resourceexhausted" in name or "quota" in name:
        message = "The AI service is busy. Please wait a moment and try again."
    else:
        message = "The AI service could not be reached. Please try again shortly."
    return AIServiceError(message)
