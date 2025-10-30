import os
import re
from datetime import timedelta
from flask import Blueprint, request, jsonify
from flask_bcrypt import Bcrypt
from itsdangerous import URLSafeTimedSerializer
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    jwt_required,
    get_jwt_identity
)
from backend.config.db import db
from backend.models.user import User
from backend.models.avatar import Avatar
import ssl
from sqlalchemy.exc import IntegrityError
ssl._create_default_https_context = ssl._create_unverified_context


# Initiera moduler
bcrypt = Bcrypt()
auth_routes = Blueprint("auth_routes", __name__)

# Serializer för lösenordsåterställning
serializer = URLSafeTimedSerializer(os.getenv("JWT_SECRET_KEY", "secret123"))


# -----------------------------------------------------------
# Hjälpfunktioner
# -----------------------------------------------------------
def generate_jwt_tokens(user):
    """Skapa både access och refresh tokens (access = 30 dagar)"""
    access_token = create_access_token(
        identity=str(user.id),
        expires_delta=timedelta(days=30)
    )
    refresh_token = create_refresh_token(
        identity=str(user.id),
        expires_delta=timedelta(days=60)  
    )
    return access_token, refresh_token



# -----------------------------------------------------------
# Register
# -----------------------------------------------------------
@auth_routes.route("/register", methods=["POST"])
def register():
    data = request.get_json()
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    # Kolla att fälten inte är tomma
    if not username or not email or not password:
        return jsonify({"error": "Både användarnamn, e-post och lösenord krävs."}), 400

    # Kontrollera lösenord (minst 8 tecken och minst en siffra)
    if len(password) < 8 or not re.search(r"\d", password):
        return jsonify({"error": "Lösenordet måste vara minst 8 tecken långt och innehålla minst en siffra."}), 400

    # Kontrollera e-postformat
    email_pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    if not re.match(email_pattern, email):
        return jsonify({"error": "Ogiltig e-postadress."}), 400

    # Kontrollera att användarnamn eller e-post inte redan finns
    if User.query.filter_by(username=username).first():
        return jsonify({"error": "Användarnamnet finns redan. Välj ett annat."}), 409

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Det finns redan ett konto med denna e-postadress."}), 409

    # Skapa ny användare
    hashed_pw = bcrypt.generate_password_hash(password).decode("utf-8")
    new_user = User(username=username, email=email, password=hashed_pw)
    db.session.add(new_user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Användarnamn eller e-post upptagen"}), 409


# -----------------------------------------------------------
# Login
# -----------------------------------------------------------
@auth_routes.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    identifier = data.get("username")  # kan vara username eller email
    password = data.get("password")

    if not identifier or not password:
        return jsonify({"error": "Både användarnamn/e-post och lösenord krävs."}), 400

    # Försök hitta användaren via username ELLER email
    user = User.query.filter(
        (User.username == identifier) | (User.email == identifier)
    ).first()

    if not user or not bcrypt.check_password_hash(user.password, password):
        return jsonify({"error": "Fel användarnamn/e-post eller lösenord."}), 401

    access_token, refresh_token = generate_jwt_tokens(user)

    return jsonify({
        "message": "Inloggning lyckades!",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "user": user.to_dict()
    }), 200


# -----------------------------------------------------------
# Refresh token
# -----------------------------------------------------------
@auth_routes.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)

    if not user:
        return jsonify({"error": "Användare hittades inte."}), 404

    new_access_token = create_access_token(
        identity=str(user.id),
        expires_delta=timedelta(days=30)
    )
    return jsonify({"access_token": new_access_token}), 200


# -----------------------------------------------------------
# Hämta inloggad användare
# -----------------------------------------------------------
@auth_routes.route("/me", methods=["GET"])
@jwt_required()
def get_logged_in_user():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)

    if not user:
        return jsonify({"error": "Användare hittades inte."}), 404

    return jsonify({
        "id": user.id,
        "username": user.username,
        "email": user.email
    }), 200


# -----------------------------------------------------------
# Hämta specifik användare
# -----------------------------------------------------------
@auth_routes.route("/users/<int:user_id>", methods=["GET"])
@jwt_required()
def get_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "Användare hittades inte"}), 404
    
    return jsonify({
        "user": user.to_dict()
    }), 200


# -----------------------------------------------------------
# Hämta användares avatar
# -----------------------------------------------------------
@auth_routes.route("/users/<int:user_id>/avatar", methods=["GET"])
@jwt_required()
def get_user_avatar(user_id):
    avatar = Avatar.query.filter_by(user_id=user_id).first()
    if not avatar:
        return jsonify({"avatar": None}), 200
    
    return jsonify({
        "avatar": avatar.to_dict()
    }), 200


# -----------------------------------------------------------
# Sök användare
# -----------------------------------------------------------
@auth_routes.route("/search", methods=["GET"])
@jwt_required()
def search_users():
    search_query = request.args.get('q', '').strip()
    
    if not search_query or len(search_query) < 2:
        return jsonify({"error": "Söksträngen måste vara minst 2 tecken"}), 400
    
    # Sök efter användarnamn som matchar (case-insensitive)
    users = User.query.filter(
        User.username.ilike(f"%{search_query}%")
    ).limit(20).all()
    
    return jsonify({
        "users": [user.to_dict() for user in users]
    }), 200


# -----------------------------------------------------------
# Glömt lösenord
# -----------------------------------------------------------
@auth_routes.route("/forgot-password", methods=["POST"])
def forgot_password():
    from sendgrid import SendGridAPIClient
    from sendgrid.helpers.mail import Mail
    
    data = request.get_json()
    email = data.get("email")

    if not email:
        return jsonify({"error": "E-post krävs"}), 400

    user = User.query.filter_by(email=email).first()
    token = serializer.dumps(email, salt="password-reset-salt")
    reset_link = f"https://agile-frontend-3.onrender.com/reset-password/{token}"

    # SendGrid
    message = Mail(
        from_email='jora.app@outlook.com',
        to_emails=email,
        subject='Återställ lösenord',
        html_content=f'Klicka här för att återställa ditt lösenord: <a href="{reset_link}">{reset_link}</a>')
    
    try:
        sg = SendGridAPIClient(os.getenv('SENDGRID_API_KEY'))
        response = sg.send(message)
        print(f"✅ Email sent! Status: {response.status_code}")
    except Exception as e:
        print(f"❌ SendGrid error: {e}")
        return jsonify({"error": "Kunde inte skicka e-post"}), 500

    return jsonify({"message": "Återställningslänk har skickats"}), 200


# -----------------------------------------------------------
# Återställ lösenord
# -----------------------------------------------------------
@auth_routes.route("/reset-password/<token>", methods=["POST"])
def reset_password(token):
    try:
        email = serializer.loads(token, salt="password-reset-salt", max_age=3600)
    except Exception:
        return jsonify({"error": "Ogiltig eller utgången token."}), 400

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"error": "Användare hittades inte."}), 404

    data = request.get_json()
    new_password = data.get("new_password")

    if not new_password or len(new_password) < 8 or not re.search(r"\d", new_password):
        return jsonify({"error": "Lösenordet måste vara minst 8 tecken och innehålla minst en siffra."}), 400

    user.password = bcrypt.generate_password_hash(new_password).decode("utf-8")
    db.session.commit()

    return jsonify({"message": "Lösenordet har uppdaterats!"}), 200