# CodeCampus AI

CodeCampus AI is a Flask and SQLAlchemy placement preparation app. The student workspace includes account registration and sign in, learning progress, an AI tutor, photo-based Snap & Solve, English/Hindi/Gujarati explanations, per-student mistake coaching, DSA and aptitude practice, PYQs, company question sets, and mock tests.

## Run locally

1. Use Python 3.10 or newer and install dependencies:

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env`. Set unique random values for `SECRET_KEY` and `JWT_SECRET_KEY`. Add a Google AI Studio key as `GEMINI_API_KEY` to enable the tutor.

3. Create missing tables, add a few original practice exercises, and start the app:

   ```powershell
   python init_db.py
   python seed_content.py
   $env:FLASK_DEBUG = "1"
   python main.py
   ```

   Open [http://127.0.0.1:5000](http://127.0.0.1:5000).

`init_db.py` uses SQLAlchemy `create_all()` and does not remove existing tables or records. It creates missing tables; it does not migrate existing table schemas. `seed_content.py` idempotently adds original DSA, aptitude, mock-test, and 20 question-library practice items, plus five general company preparation guides with original sample questions. The company samples are not official company papers. The default database is `instance/codecampus.db`. Set `DATABASE_URL` to use another SQLAlchemy database URL.

Reset links are printed to the server terminal only when `FLASK_DEBUG=1`; use debug mode only for local development. Reset tokens are stored as hashes and expire after 15 minutes.

## APIs

- `POST /api/auth/register`, `POST /api/auth/login`, `GET/PATCH /api/auth/profile`
- `POST /api/auth/password-reset/request`, `POST /api/auth/password-reset/confirm`
- `GET /api/dashboard`, `POST /api/dashboard/progress`
- `GET /api/dsa/questions`, `POST /api/dsa/questions/<id>/progress`
- `GET /api/aptitude/questions`, `POST /api/aptitude/questions/<id>/answer`
- `GET /api/pyq/questions`
- `GET /api/companies`, `GET /api/companies/<id>/questions`
- `POST /api/contact` (public contact form; repeat messages are rate-limited by email)
- `GET /api/mock-tests`, `GET /api/mock-tests/<id>`, `POST /api/mock-tests/<id>/submit`
- `POST /api/ai/tutor`, `POST /api/ai/study-plan`, `GET /api/ai/test-analysis/<attempt_id>`
- `POST /api/ai/snap-solve` (multipart image, optional doubt, language)
- `POST /api/mistakes/report`, `GET /api/mistakes/weak-topics`, `POST /api/mistakes/practise-again`

AI endpoints use only `gemma-4-26b-a4b-it` through the Google GenAI SDK and require JWT authentication. Images are validated and sent in memory; they are not written to disk. Generated practice questions and mistakes are stored with the student's user ID.

Student-specific routes require an `Authorization: Bearer <access_token>` header. Content APIs read the question and company guide tables. The question library labels seeded items as practice questions. Company guides link to verified official careers pages and avoid claiming to represent official papers or hiring steps.

## Checks

Run the isolated authentication and app smoke tests:

```powershell
python -m unittest test_auth -v
```

The tests use an in-memory SQLite database and do not alter the local app database. To check Python syntax, run `python -m compileall app main.py init_db.py seed_content.py test_auth.py`.
