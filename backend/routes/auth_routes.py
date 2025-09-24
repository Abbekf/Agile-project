from flask import Blueprint, request, jsonify
from flask_bcrypt import Bcrypt
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    jwt_required,
    get_jwt_identity
)
from backend.config.db import db
from backend.models.user import User
from backend.utils.auth import get_user_role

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

    if not username or not email or not password:
        return jsonify(error="Both username, email and password are required."), 400

    if User.query.filter_by(username=username).first():
        return jsonify(error="Username already exists. Please choose another one."), 409

    if User.query.filter_by(email=email).first():
        return jsonify(error="You already have an account."), 409

    hashed_pw = bcrypt.generate_password_hash(password).decode("utf-8")
    new_user = User(username=username, email=email, password=hashed_pw)
    db.session.add(new_user)
    db.session.commit()

    return jsonify(message="User registered successfully!"), 201

@auth_routes.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify(error="Both username and password are required."), 400

    user = User.query.filter_by(username=username).first()
    if not user or not bcrypt.check_password_hash(user.password, password):
        return jsonify(error="Incorrect username or password."), 401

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

