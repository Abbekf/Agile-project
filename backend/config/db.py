import os
from flask import g
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def get_database_uri():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL är inte satt i miljön.")

    # Om det är en fil och inte en URI — använd SQLite
    if not database_url.startswith(("sqlite://", "postgres://", "postgresql://")):
        base_dir = os.path.abspath(os.path.dirname(__file__))
        db_path = os.path.join(base_dir, "../../", database_url)
        database_url = f"sqlite:///{os.path.abspath(db_path)}"

    # Fix för Render (postgres:// → postgresql://)
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    return database_url


def init_db(app):
    app.config["SQLALCHEMY_DATABASE_URI"] = get_database_uri()
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    @app.teardown_appcontext
    def close_db(exception=None):
        db_session = g.pop("db", None)
        if db_session is not None:
            db_session.close()

    with app.app_context():
        db.create_all()

def get_db():
    if "db" not in g:
        g.db = db.session
    return g.db
