from flask import Blueprint
from app.extensions import db
from app.models.company import Company, CompanyQuestion

company_bp = Blueprint("company", __name__, url_prefix="/api/companies")


@company_bp.get("")
def companies():
    rows = Company.query.order_by(Company.name.asc()).limit(100).all()
    return {"companies": [{"id": row.id, "name": row.name, "industry": row.industry,
                            "description": row.description,
                            "question_count": len(row.questions)} for row in rows]}


@company_bp.get("/<int:company_id>/questions")
def questions(company_id):
    if db_company := db.session.get(Company, company_id):
        rows = CompanyQuestion.query.filter_by(company_id=company_id).order_by(CompanyQuestion.id.desc()).limit(100).all()
        return {"company": db_company.name, "questions": [{"id": row.id, "question": row.question,
                   "category": row.category, "difficulty": row.difficulty,
                   "answer": row.answer, "explanation": row.explanation} for row in rows]}
    return {"error": "Company not found."}, 404
