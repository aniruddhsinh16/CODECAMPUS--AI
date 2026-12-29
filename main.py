
from app import create_app
from app.services.ai_service import ask_gemini
from flask import render_template, request, jsonify

app = create_app()
@app.route('/')
def home():
    return jsonify({
        "message": "CodeCampus AI API is running!"
    }), 200


@app.route('/ask', methods=['POST'])
def ask():
    try:
        data = request.get_json(silent=True) or {}
        question = data.get("question", "").strip()

        if not question:
            return jsonify({"error": "Question is required."}), 400

        answer = ask_gemini(question)

        return jsonify({"answer": answer}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True)
