from flask import Blueprint, request, jsonify
from flask_bcrypt import Bcrypt
import re
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    jwt_required,
    get_jwt_identity
)
from backend.config.db import db
from backend.models.user import User

bcrypt = Bcrypt()
auth_routes = Blueprint("auth_routes", __name__)

# Funktion för att skapa både access och refresh token
def generate_jwt_tokens(user):
    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))
    return access_token, refresh_token



@auth_routes.route("/register", methods=["POST"])
def register():
    data = request.get_json()
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

        # kolla att fälten inte är tomma
    if not username or not email or not password:
        return jsonify(error="Både användarnamn, e-post och lösenord krävs."), 400

        # kontrollera lösenord (minst 8 tecken och minst en siffra)
    if len(password) < 8 or not re.search(r"\d", password):
        return jsonify(error="Lösenordet måste vara minst 8 tecken långt och innehålla minst en siffra."), 400

        # kontrollera att e-post ser rimlig ut
    email_pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    if not re.match(email_pattern, email):
        return jsonify(error="Ogiltig e-postadress."), 400

    # kolla om användarnamn redan finns
    if User.query.filter_by(username=username).first():
        return jsonify(error="Användarnamnet finns redan. Välj ett annat."), 409

    #  kolla om e-post redan används
    if User.query.filter_by(email=email).first():
        return jsonify(error="Det finns redan ett konto med denna e-postadress."), 409

    hashed_pw = bcrypt.generate_password_hash(password).decode("utf-8")
    new_user = User(username=username, email=email, password=hashed_pw)
    db.session.add(new_user)
    db.session.commit()

    return jsonify(message="User registered successfully!"), 201

@auth_routes.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    identifier = data.get("username")
    password = data.get("password")

    if not identifier or not password:
        return jsonify(error="Både användarnamn/e-post och lösenord krävs."), 400

    # försök hitta användaren via username ELLER email
    user = User.query.filter(
        (User.username == identifier) | (User.email == identifier)
    ).first()

    if not user or not bcrypt.check_password_hash(user.password, password):
        return jsonify(error="Fel användarnamn/e-post eller lösenord."), 401

    access_token, refresh_token = generate_jwt_tokens(user)

    return jsonify(
        message="Login successful",
        access_token=access_token,
        refresh_token=refresh_token,
        user=user.to_dict()
    ), 200


# Endpoint för att hämta ny access token via refresh token
@auth_routes.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)

    new_access_token = create_access_token(
    identity=str(user.id),
)

    return jsonify(access_token=new_access_token), 200

# Hämta inloggad användares information
@auth_routes.route("/me", methods=["GET"])
@jwt_required()
def get_logged_in_user():
    user_id = get_jwt_identity()  # Hämtar ID från token
    user = User.query.get(user_id)

    if not user:
        return jsonify(error="Användare hittades inte."), 404

    return jsonify({
        "id": user.id,
        "username": user.username,
    }), 200