import os
from flask import Flask
from app.extensions import db


def create_app(test_config=None):
    app = Flask(__name__)

    app.config["SECRET_KEY"] = os.getenv(
        "SECRET_KEY",
        "codecampus-development-secret"
    )

    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///codecampus.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    from app.routes.auth import auth_bp
    app.register_blueprint(auth_bp)

    return app