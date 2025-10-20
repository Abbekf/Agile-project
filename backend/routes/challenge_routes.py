# backend/routes/challenge_routes.py

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from backend.utils.auth import get_current_user_id
from backend.controllers.challenge_controller import (
    create_challenge,
    list_user_challenges,
    join_challenge,
    leave_challenge,
    complete_challenge,
    get_challenge, complete_participation,
    delete_challenge, list_all_challenges, update_challenge, count_participants, list_participants
)

challenge_routes = Blueprint("challenge_routes", __name__)

@challenge_routes.post("/challenges")
@jwt_required()
def route_create_challenge():
    user_id = get_current_user_id()
    data = request.get_json(silent=True) or {}
    result, status = create_challenge(data, user_id)
    return jsonify(result), status


@challenge_routes.get("/challenges")
@jwt_required()
def route_list_challenges():
    user_id = get_current_user_id()
    result, status = list_user_challenges(user_id)
    return jsonify(result), status


@challenge_routes.post("/<int:challenge_id>/join")
@jwt_required()
def route_join_challenge(challenge_id):
    user_id = get_current_user_id()
    result, status = join_challenge(challenge_id, user_id)
    return jsonify(result), status


@challenge_routes.post("/<int:challenge_id>/leave")
@jwt_required()
def route_leave_challenge(challenge_id):
    user_id = get_current_user_id()
    result, status = leave_challenge(challenge_id, user_id)
    return jsonify(result), status


@challenge_routes.patch("/challenges/<int:challenge_id>/complete")
@jwt_required()
def route_complete_challenge(challenge_id):
    user_id = get_current_user_id()
    result, status = complete_challenge(challenge_id, user_id)
    return jsonify(result), status


@challenge_routes.get("/challenges/<int:challenge_id>")
@jwt_required()
def route_get_challenge(challenge_id):
    user_id = get_current_user_id()
    result, status = get_challenge(challenge_id, user_id)
    return jsonify(result), status


@challenge_routes.delete("/challenges/<int:challenge_id>")
@jwt_required()
def route_delete_challenge(challenge_id):
    user_id = get_current_user_id()
    result, status = delete_challenge(challenge_id, user_id)
    return jsonify(result), status

# Testa om det fungerar
@challenge_routes.get("/all")
@jwt_required()
def route_list_all_challenges():
    """
    Returnerar alla challenges (host + alla andra)
    """
    result, status = list_all_challenges()
    return jsonify(result), status

@challenge_routes.patch("/<int:challenge_id>")
@jwt_required()
def route_update_challenge(challenge_id):
    """
    Uppdatera challenge (endast host kan uppdatera)
    """
    user_id = get_current_user_id()
    data = request.get_json(silent=True) or {}
    result, status = update_challenge(challenge_id, user_id, data)
    return jsonify(result), status

@challenge_routes.post("/challenges/<int:challenge_id>/complete-participation")
@jwt_required()
def route_complete_participation(challenge_id):
    user_id = get_current_user_id()
    result, status = complete_participation(challenge_id, user_id)
    return jsonify(result), status

@challenge_routes.get("/<int:challenge_id>/participants/count")
@jwt_required()
def route_count_participants(challenge_id):
    result, status = count_participants(challenge_id)
    return jsonify(result), status

@challenge_routes.get("/<int:challenge_id>/participants")
@jwt_required()
def route_list_participants(challenge_id):
    result, status = list_participants(challenge_id)
    return jsonify(result), status