import os
from flask import g
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def get_database_uri():
    """Return correct database URI based on environment."""
    database_url = os.getenv("DATABASE_URL")

    # If DATABASE_URL is not set, use local SQLite
    if not database_url:
        base_dir = os.path.abspath(os.path.dirname(__file__))
        db_path = os.path.join(base_dir, "../../", "local.db")
        return f"sqlite:///{os.path.abspath(db_path)}"

    # Fix for Render (convert postgres:// to postgresql://)
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+psycopg2://", 1)

    return database_url


# db.py
def init_db(app):
    app.config["SQLALCHEMY_DATABASE_URI"] = get_database_uri()
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)

    @app.teardown_appcontext
    def close_db(exception=None):
        db_session = g.pop("db", None)
        if db_session is not None:
            db_session.close()

    if os.getenv("FLASK_ENV") != "production" or os.getenv("INIT_DB") == "1":
        with app.app_context():
            db.create_all()



def get_db():
    """Get SQLAlchemy session."""
    if "db" not in g:
        g.db = db.session
    return g.db
