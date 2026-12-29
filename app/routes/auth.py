
import re
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from flask import Blueprint, request, jsonify, current_app, url_for
from app.extensions import db
from app.models.user import User
from app.models.password_reset import PasswordResetToken
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")
RESET_REQUEST_MESSAGE = (
    "If an account exists for that email, a password reset link is available in the "
    "development server terminal when debug mode is enabled."
)


# STUDENT REGISTRATION
@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    raw_name, raw_email, password = data.get("name"), data.get("email"), data.get("password")
    if not all(isinstance(value, str) for value in (raw_name, raw_email, password)):
        return jsonify({"error": "Name, email and password must be text."}), 400
    name = raw_name.strip()
    email = raw_email.strip().lower()

    if not name or not email or not password:
        return jsonify({
            "error": "Name, email and password are required."
        }), 400

    if len(password) < 8:
        return jsonify({
            "error": "Password must be at least 8 characters."
        }), 400

    if len(name) > 100 or len(email) > 150 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        return jsonify({"error": "Enter a valid name and email address."}), 400
    if len(password) > 128:
        return jsonify({"error": "Password must be 128 characters or fewer."}), 400

    existing_user = User.query.filter_by(email=email).first()

    if existing_user:
        return jsonify({
            "error": "Email is already registered."
        }), 409

    user = User(name=name, email=email)
    user.set_password(password)

    try:
        db.session.add(user)
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Unable to create account right now."}), 500

    return jsonify({
        "message": "Registration successful!",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }
    }), 201

# PROTECTED STUDENT PROFILE
@auth_bp.route("/profile", methods=["GET"])
@jwt_required()
def profile():

    user_id = get_jwt_identity()

    user = db.session.get(User, int(user_id))

    if not user:
        return jsonify({
            "error": "User not found."
        }), 404

    return jsonify({
        "message": "Profile fetched successfully!",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }
    }), 200


@auth_bp.route("/profile", methods=["PATCH"])
@jwt_required()
def update_profile():
    data = request.get_json(silent=True) or {}
    name = data.get("name")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
        return jsonify({"error": "Name must contain 1 to 100 characters."}), 400
    user = db.session.get(User, int(get_jwt_identity()))
    if not user:
        return jsonify({"error": "User not found."}), 404
    user.name = name.strip()
    db.session.commit()
    return jsonify({"message": "Profile updated.", "user": {
        "id": user.id, "name": user.name, "email": user.email,
    }})


@auth_bp.post("/password-reset/request")
def request_password_reset():
    data = request.get_json(silent=True) or {}
    email = data.get("email")
    if not isinstance(email, str) or len(email) > 150:
        return jsonify({"message": RESET_REQUEST_MESSAGE}), 200
    user = User.query.filter_by(email=email.strip().lower()).first()
    if user:
        now = datetime.now(timezone.utc)
        PasswordResetToken.query.filter_by(user_id=user.id, used_at=None).update(
            {"used_at": now}, synchronize_session=False
        )
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        db.session.add(PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=now + timedelta(minutes=15),
        ))
        db.session.commit()
        if current_app.debug:
            reset_link = url_for("reset_password_page", token=raw_token, _external=True)
            print(f"Password reset link (debug only): {reset_link}")
    return jsonify({"message": RESET_REQUEST_MESSAGE}), 200


@auth_bp.post("/password-reset/confirm")
def confirm_password_reset():
    data = request.get_json(silent=True) or {}
    token, password = data.get("token"), data.get("password")
    invalid_message = "This reset link is invalid or expired. Request a new one to continue."
    if not isinstance(token, str) or not isinstance(password, str):
        return jsonify({"error": invalid_message}), 400
    if len(password) < 8 or len(password) > 128:
        return jsonify({"error": "Password must be 8 to 128 characters."}), 400
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)
    reset = PasswordResetToken.query.filter(
        PasswordResetToken.token_hash == token_hash,
        PasswordResetToken.used_at.is_(None),
        PasswordResetToken.expires_at > now,
    ).first()
    if reset is None:
        return jsonify({"error": invalid_message}), 400
    user = db.session.get(User, reset.user_id)
    if user is None:
        return jsonify({"error": invalid_message}), 400
    user.set_password(password)
    reset.used_at = now
    db.session.commit()
    return jsonify({"message": "Password reset successful. You can now sign in."})

# STUDENT LOGIN
@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    raw_email, password = data.get("email"), data.get("password")
    if not isinstance(raw_email, str) or not isinstance(password, str):
        return jsonify({"error": "Email and password must be text."}), 400
    email = raw_email.strip().lower()

    if not email or not password or len(email) > 150 or len(password) > 128:
        return jsonify({
            "error": "Email and password are required."
        }), 400

    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        return jsonify({
            "error": "Invalid email or password."
        }), 401

    # Generate JWT access token
    access_token = create_access_token(
        identity=str(user.id)
    )

    return jsonify({
        "message": "Login successful!",
        "access_token": access_token,
        "token_type": "Bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }
    }), 200
