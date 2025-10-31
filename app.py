import os
from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv
from flask_jwt_extended import JWTManager
from datetime import timedelta
from flask_mail import Mail
from backend.routes.auth_routes import auth_routes
from backend.routes.avatar_routes import avatar_routes
from backend.routes.challenge_routes import challenge_routes
from backend.config.db import init_db
from backend.routes.auth_routes import bcrypt as auth_bcrypt
import traceback

# Ladda miljövariabler från .env
load_dotenv()

# Skapa mail-instans globalt
mail = Mail()

def create_app():
    app = Flask(__name__)

    auth_bcrypt.init_app(app)
    # ✅ KORRIGERAD CORS-KONFIGURATION FÖR RENDER
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # JWT-konfiguration
    app.config['JWT_SECRET_KEY'] = os.getenv("JWT_SECRET_KEY", "secret123")
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=15)
    app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(days=30)

    # 📨 Mail-konfiguration
    app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER')
    app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
    app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS') == 'True'
    app.config['MAIL_USE_SSL'] = os.getenv('MAIL_USE_SSL') == 'True'
    app.config['MAIL_USERNAME'] = os.getenv("MAIL_USERNAME")
    app.config['MAIL_PASSWORD'] = os.getenv("MAIL_PASSWORD")
    mail.init_app(app)

    # Initiera databasen
    init_db(app)

    # Initiera JWT
    jwt = JWTManager(app)

    # Registrera routes
    app.register_blueprint(auth_routes, url_prefix='/api/auth')
    app.register_blueprint(avatar_routes, url_prefix='/api/avatar')
    app.register_blueprint(challenge_routes, url_prefix='/api/challenge')

    @app.errorhandler(Exception)
    def handle_any_error(e):
        import traceback
        # Logga felet och hela stacktracen i Render-logs
        app.logger.error("🔥 Unhandled error: %s", str(e))
        traceback.print_exc()
        return {"message": "Server error"}, 500
    
    @app.route("/healthz")
    def healthz():
        return {"status": "ok"}, 200


    @app.route('/')
    def landing_page():
        return '<h1>HEJ Vårt Agila Projekt!</h1><p>API:et körs</p>'

    return app  # ✅ VIKTIGT: Returnera app objektet




# ✅ KORRIGERAD: Skapa app-instansen korrekt
app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)