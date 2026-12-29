"""Add a small set of original practice content without changing student data."""
from app import create_app, models  # noqa: F401
from app.extensions import db
from app.models import AptitudeQuestion, DSAQuestion, MockTest, MockTestQuestion
from app.services.seed_library import seed_library_content

app = create_app()

DSA_CONTENT = [
    {
        "title": "Find the first repeated value",
        "description": "Given a list of integers, return the first value whose second occurrence appears earliest. Return None when every value is unique.",
        "topic": "Arrays and hashing", "difficulty": "Easy",
        "example_input": "[4, 2, 7, 2, 4]", "example_output": "2",
        "constraints": "Aim for O(n) time using a set.",
    },
    {
        "title": "Longest run of consecutive values",
        "description": "Given an unsorted list of integers, return the length of its longest run of consecutive values.",
        "topic": "Arrays and hashing", "difficulty": "Medium",
        "example_input": "[8, 3, 4, 10, 2, 9]", "example_output": "3",
        "constraints": "Try to solve this in O(n) average time.",
    },
    {
        "title": "Normalize a sentence",
        "description": "Return a sentence with leading and trailing spaces removed and every sequence of internal spaces replaced by one space.",
        "topic": "Strings", "difficulty": "Easy",
        "example_input": '"  learn   by doing  "', "example_output": '"learn by doing"',
        "constraints": "Consider how your language handles whitespace-only input.",
    },
]

APTITUDE_CONTENT = [
    ("A bus covers 150 km in 3 hours. What is its average speed?", "Quantitative aptitude", "Easy", "40 km/h", "50 km/h", "60 km/h", "75 km/h", "B", "Average speed is distance divided by time: 150 ÷ 3 = 50 km/h."),
    ("A price of 800 is increased by 10%. What is the new price?", "Quantitative aptitude", "Easy", "810", "840", "880", "900", "C", "Ten percent of 800 is 80, so the new price is 880."),
    ("What number comes next: 3, 8, 15, 24, 35, …?", "Logical reasoning", "Medium", "42", "46", "48", "50", "C", "The differences are 5, 7, 9, and 11. The next difference is 13, giving 48."),
    ("If 5 workers finish a task in 12 days at the same rate, how many days would 10 workers need?", "Quantitative aptitude", "Medium", "4", "6", "8", "10", "B", "The total work is 5 × 12 = 60 worker-days. With 10 workers, it takes 6 days."),
]

app.app_context().push()
db.create_all()
added = {"dsa": 0, "aptitude": 0, "mock_tests": 0}
for item in DSA_CONTENT:
    if not DSAQuestion.query.filter_by(title=item["title"]).first():
        db.session.add(DSAQuestion(**item))
        added["dsa"] += 1
for question, category, difficulty, a, b, c, d, correct, explanation in APTITUDE_CONTENT:
    if not AptitudeQuestion.query.filter_by(question=question).first():
        db.session.add(AptitudeQuestion(question=question, category=category, difficulty=difficulty,
            option_a=a, option_b=b, option_c=c, option_d=d, correct_answer=correct,
            explanation=explanation))
        added["aptitude"] += 1
db.session.flush()
test = MockTest.query.filter_by(title="Placement fundamentals · practice").first()
if test is None:
    test = MockTest(title="Placement fundamentals · practice",
                    description="A short original practice set covering arithmetic and reasoning.",
                    category="Aptitude", duration_minutes=12, total_marks=3)
    test.questions.extend([
        MockTestQuestion(question="A team completes 18 tasks in 6 hours. At the same rate, how many tasks in 10 hours?",
                         option_a="24", option_b="27", option_c="30", option_d="36", correct_answer="C", marks=1),
        MockTestQuestion(question="Which value is the median of 2, 5, 7, 9, 12?",
                         option_a="5", option_b="7", option_c="9", option_d="12", correct_answer="B", marks=1),
        MockTestQuestion(question="A notebook costs 60 after a 25% discount. What was its original price?",
                         option_a="75", option_b="80", option_c="85", option_d="90", correct_answer="B", marks=1),
    ])
    db.session.add(test)
    added["mock_tests"] = 1
db.session.commit()
print("Original practice content added:", added)
print("Question library and company guides added:", seed_library_content())
print("No existing student records or content were removed.")
