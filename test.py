from app import app
from backend.config.db import db
from sqlalchemy import text

with app.app_context():
    with db.engine.connect() as conn:
        conn.execute(text("ALTER TABLE challenge_participants ADD COLUMN score INTEGER"))
        conn.commit()

print("Kolumn 'score' tillagd!")
