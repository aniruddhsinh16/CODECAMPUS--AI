import os
import secrets
from flask import Flask, render_template
from dotenv import load_dotenv
from app.extensions import db, jwt


def create_app(test_config=None):
    load_dotenv()
    app = Flask(__name__, template_folder="../templates", static_folder="../static")

    app.config["SECRET_KEY"] = os.getenv(
        "SECRET_KEY",
        secrets.token_hex(32)
    )

    app.config["JWT_SECRET_KEY"] = os.getenv(
        "JWT_SECRET_KEY",
        app.config["SECRET_KEY"]
    )

    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL", "sqlite:///codecampus.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    jwt.init_app(app)

    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.dsa import dsa_bp
    from app.routes.aptitude import aptitude_bp
    from app.routes.pyq import pyq_bp
    from app.routes.company import company_bp
    from app.routes.mock_test import mock_test_bp
    from app.routes.ai import ai_bp
    from app.routes.mistakes import mistakes_bp
    from app.routes.contact import contact_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(dsa_bp)
    app.register_blueprint(aptitude_bp)
    app.register_blueprint(pyq_bp)
    app.register_blueprint(company_bp)
    app.register_blueprint(mock_test_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(mistakes_bp)
    app.register_blueprint(contact_bp)

    from app.models import User
    @jwt.user_lookup_loader
    def load_user(_jwt_header, jwt_data):
        try:
            return db.session.get(User, int(jwt_data["sub"]))
        except (TypeError, ValueError):
            return None

    @app.errorhandler(404)
    def not_found(_error):
        return {"error": "Resource not found."}, 404

    @app.errorhandler(500)
    def internal_error(_error):
        db.session.rollback()
        return {"error": "An internal error occurred."}, 500

    @app.errorhandler(413)
    def payload_too_large(_error):
        return {"error": "Image upload is too large. Choose an image under 8 MB."}, 413

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/")
    def home():
        return render_template("landing.html")

    @app.get("/login")
    def login_page():
        return render_template("index.html")

    @app.get("/app")
    def student_app():
        return render_template("index.html")

    @app.get("/about")
    def about_page():
        return render_template("about.html")

    @app.get("/help")
    def help_page():
        return render_template("help.html")

    @app.get("/contact")
    def contact_page():
        return render_template("contact.html")

    @app.get("/privacy")
    def privacy_page():
        return render_template("privacy.html")

    @app.get("/forgot-password")
    def forgot_password_page():
        return render_template("forgot_password.html")

    @app.get("/reset-password")
    def reset_password_page():
        return render_template("reset_password.html")

    return app

from dotenv import load_dotenv

load_dotenv()
