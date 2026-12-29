from app import create_app
from app.extensions import db
from app import models

app = create_app()

with app.app_context():
    tables = db.inspect(db.engine).get_table_names()

    print("Database Tables:")
    for table in tables:
        print("-", table)