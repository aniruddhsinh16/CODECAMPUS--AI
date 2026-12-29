from app.services.ai_service import ask_gemini

answer = ask_gemini(
    "Explain what an array is in Java with a simple example."
)

print("\nGemma 4 Response:\n")
print(answer)