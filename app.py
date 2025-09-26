import os
from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv
from flask_jwt_extended import JWTManager
from datetime import timedelta
from backend.routes.auth_routes import auth_routes
from backend.config.db import init_db

# Ladda miljövariabler från .env-fil
load_dotenv()

def create_app():
    app = Flask(__name__)

    # Specifik CORS-konfiguration
    CORS(app, resources={r"/api/*": {"origins": "*"}})  # Endast för utveckling!

    # Sätt upp databasen
    basedir = os.path.abspath(os.path.dirname(__file__))
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'instance/app.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # JWT-konfiguration
    app.config['JWT_SECRET_KEY'] = os.getenv("JWT_SECRET_KEY", "secret123")
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=15)
    app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(days=30)

    # Initiera databasen
    init_db(app)

    # Initiera JWT
    jwt = JWTManager(app)

    # Registrera route Blueprint
    app.register_blueprint(auth_routes, url_prefix='/api/auth')

    @app.route('/')
    def hello_world():
        return '<h1>Hello, World!</h1>'

    return app


app = create_app()

if __name__ == '__main__':
    # Flask utvecklingsserver (för dev)
    app.run(host='0.0.0.0', port=5000, debug=True)
