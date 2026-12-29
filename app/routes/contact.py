import re
from datetime import datetime, timedelta, timezone
from flask import Blueprint, request
from sqlalchemy import and_

from app.extensions import db
from app.models.contact_message import ContactMessage

contact_bp = Blueprint("contact", __name__, url_prefix="/api/contact")
EMAIL_PATTERN = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
REPEAT_WINDOW = timedelta(minutes=1)


@contact_bp.post("")
def submit_contact_message():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {"error": "Please complete the contact form."}, 400

    values = {key: data.get(key) for key in ("name", "email", "subject", "message")}
    if any(not isinstance(value, str) for value in values.values()):
        return {"error": "Name, email, subject and message are required."}, 400
    name, email, subject, message = (values[key].strip() for key in ("name", "email", "subject", "message"))
    email = email.lower()
    if not name or len(name) > 100:
        return {"error": "Enter a name of 1 to 100 characters."}, 400
    if not email or len(email) > 150 or not EMAIL_PATTERN.fullmatch(email):
        return {"error": "Enter a valid email address."}, 400
    if not subject or len(subject) > 160:
        return {"error": "Enter a subject of 1 to 160 characters."}, 400
    if len(message) < 10 or len(message) > 5000:
        return {"error": "Message must be between 10 and 5,000 characters."}, 400

    cutoff = datetime.now(timezone.utc) - REPEAT_WINDOW
    recent = ContactMessage.query.filter(and_(
        ContactMessage.email == email,
        ContactMessage.created_at >= cutoff,
    )).first()
    if recent:
        return {"error": "A message from this email was just received. Please wait a minute before sending another."}, 429

    record = ContactMessage(name=name, email=email, subject=subject, message=message)
    try:
        db.session.add(record)
        db.session.commit()
    except Exception:
        db.session.rollback()
        return {"error": "We could not save your message right now. Please try again shortly."}, 500
    return {"message": "Your message has been saved. Thank you for contacting us."}, 201
