"""Optional live check for the configured Gemma 4 API connection."""
from app.services.ai_service import AIServiceError, MODEL_NAME, ask_gemini


if __name__ == "__main__":
    try:
        response = ask_gemini("Reply with the single word READY.")
    except AIServiceError as error:
        print(f"Gemma 4 connection unavailable: {error}")
    else:
        print(f"Gemma 4 connection succeeded ({MODEL_NAME}); response received: {bool(response)}")
