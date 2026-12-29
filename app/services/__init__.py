
import os
from flask import Flask
from app.extensions import db


def create_app():
    app = Flask(__name__)

    app.config["SECRET_KEY"] = os.getenv(
        "SECRET_KEY",
        "codecampus-development-secret"
    )

    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///codecampus.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    return app
