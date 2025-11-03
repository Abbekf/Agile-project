from backend.config.db import db
from app import app

with app.app_context():
    db.create_all()
    print("✅ Databasen och tabellerna har skapats!")
