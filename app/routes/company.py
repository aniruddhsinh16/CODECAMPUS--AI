from flask import Blueprint
from app.extensions import db
from app.models.company import Company, CompanyQuestion

company_bp = Blueprint("company", __name__, url_prefix="/api/companies")
GUIDE_TOPICS = ["Data structures and algorithms", "Aptitude and logical reasoning",
                "DBMS and SQL", "Operating systems", "Computer networks", "Object-oriented programming",
                "Communication and project discussion"]
GUIDE_CHECKLIST = ["Review core concepts and practise explaining your reasoning.",
                   "Solve a few original problems in the topics you want to strengthen.",
                   "Prepare to discuss one project, your decisions, and trade-offs.",
                   "Read the role description and application instructions on the official careers page."]


@company_bp.get("")
def companies():
    rows = Company.query.order_by(Company.name.asc()).limit(100).all()
    return {"companies": [{"id": row.id, "name": row.name, "industry": row.industry,
                            "description": row.description,
                            "official_website": row.official_website,
                            "question_count": sum(1 for question in row.questions
                                                   if (question.question_source or "").casefold() == "practice")}
                    for row in rows]}


@company_bp.get("/<int:company_id>/questions")
def questions(company_id):
    if db_company := db.session.get(Company, company_id):
        rows = CompanyQuestion.query.filter_by(company_id=company_id, question_source="Practice").order_by(
            CompanyQuestion.id.asc()
        ).limit(100).all()
        return {"company": db_company.name, "description": db_company.description,
                "official_website": db_company.official_website,
                "topics": GUIDE_TOPICS, "checklist": GUIDE_CHECKLIST,
                "guide_notice": "General preparation guide, not an official company paper",
                "questions": [{"id": row.id, "question": row.question,
                   "category": row.category, "difficulty": row.difficulty,
                   "answer": row.answer, "explanation": row.explanation,
                   "question_source": ("Practice question" if (row.question_source or "").casefold() == "practice"
                                       else "Source entry")} for row in rows]}
    return {"error": "Company not found."}, 404
