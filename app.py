import os
from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv
from flask_jwt_extended import JWTManager
from datetime import timedelta
from backend.routes.auth_routes import auth_routes
from backend.config.db import init_db

from backend.routes.challenge_routes import challenge_routes

# Ladda miljövariabler från .env
load_dotenv()

def create_app():
    app = Flask(__name__)

    # Specifik CORS-konfiguration 
    CORS(app, supports_credentials=True,
        resources={r"/api/*": {"origins": ["http://localhost:5173", "http://127.0.0.1:5173"]}})

    # JWT-konfiguration
    app.config['JWT_SECRET_KEY'] = os.getenv("JWT_SECRET_KEY", "secret123")
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=15)
    app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(days=30)

    # ⬇️ Lägg till dessa två rader ⬇️
    app.config["JWT_TOKEN_LOCATION"] = ["cookies"]   # leta token i cookies (inte headers)
    app.config["JWT_COOKIE_CSRF_PROTECT"] = False    # förenkla i dev (slipp CSRF-header)

    # Initiera databasen (tar hand om URI och create_all)
    init_db(app)

        # Initiera JWT
    jwt = JWTManager(app)

    # Registrera routes
    app.register_blueprint(auth_routes, url_prefix='/api/auth')
    app.register_blueprint(challenge_routes, url_prefix="/api")

    @app.route('/')
    def landing_page():
        return '<h1>HEJ Vårt Agila Projekt!</h1><p>API:et körs</p>'

    return app

# Detta är WSGI-applikationen som Gunicorn använder
app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
