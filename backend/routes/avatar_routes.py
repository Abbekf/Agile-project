# backend/routes/avatar_routes.py
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from backend.controllers.avatar_controller import create_avatar, get_avatar_by_user, update_avatar

avatar_routes = Blueprint('avatar_routes', __name__)

# CREATE
@avatar_routes.route('/', methods=['POST'])
@jwt_required()
def create_avatar_route():
    data = request.get_json()
    if not data or 'user_id' not in data:
        return jsonify({'error': 'user_id krävs'}), 400
    avatar = create_avatar(data)
    return jsonify(avatar), 201

# GET (by user_id)
@avatar_routes.route('/<int:user_id>', methods=['GET'])
@jwt_required()
def get_avatar_route(user_id):
    avatar = get_avatar_by_user(user_id)
    if not avatar:
        return jsonify({'error': 'Avatar ej hittad'}), 404
    return jsonify(avatar), 200

# UPDATE
@avatar_routes.route('/<int:user_id>', methods=['PUT'])
@jwt_required()
def update_avatar_route(user_id):
    data = request.get_json()
    avatar = update_avatar(user_id, data)
    if not avatar:
        return jsonify({'error': 'Avatar ej hittad'}), 404
    return jsonify(avatar), 200
