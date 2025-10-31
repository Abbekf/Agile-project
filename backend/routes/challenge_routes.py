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
    get_challenge, complete_participation, mark_did_not_pass,
    delete_challenge, list_all_challenges, update_challenge, count_participants, list_participants
)
from backend.models.challenge import Challenge
from backend.models.challenge_participants import ChallengeParticipant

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
    """
    Returnerar alla challenges för inloggad användare med KORREKT score
    """
    try:
        user_id = get_current_user_id()
        
        # Hämta utmaningar där användaren är värd
        hosted_challenges = Challenge.query.filter_by(host_id=user_id).all()
        
        # Hämta utmaningar där användaren deltar
        participant_challenges = Challenge.query.join(
            ChallengeParticipant
        ).filter(
            ChallengeParticipant.user_id == user_id
        ).all()
        
        # Kombinera och ta bort dubletter
        all_challenges = list(set(hosted_challenges + participant_challenges))
        
        challenges_data = []
        for challenge in all_challenges:
            # Hämta alla participants för denna challenge
            participants = ChallengeParticipant.query.filter_by(
                challenge_id=challenge.id
            ).all()
            
            challenges_data.append({
                'id': challenge.id,
                'title': challenge.title,
                'description': challenge.description,
                'start_at': challenge.start_at.isoformat() if challenge.start_at else None,
                'deadline_at': challenge.deadline_at.isoformat() if challenge.deadline_at else None,
                'host': {
                    'id': challenge.host.id,
                    'username': challenge.host.username,
                    'email': challenge.host.email
                },
                'participants': [{
                    'id': p.user.id,
                    'username': p.user.username,
                    'email': p.user.email,
                    'status': p.status,
                    'result': p.result,
                    'score': challenge.score  # ANVÄND challenge.score här
                } for p in participants]
            })
        
        return jsonify(challenges_data), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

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

@challenge_routes.patch("/<int:challenge_id>/complete")
@jwt_required()
def route_complete_challenge(challenge_id):
    user_id = get_current_user_id()
    result, status = complete_challenge(challenge_id, user_id)
    return jsonify(result), status

@challenge_routes.route("/<int:challenge_id>/did_not_pass", methods=["PATCH"])
@jwt_required()
def mark_did_not_pass_route(challenge_id):
    """
    Endpoint för att markera deltagarens resultat som 'did_not_pass'.
    """
    user_id = get_current_user_id()
    result, status_code = mark_did_not_pass(challenge_id, user_id)
    return jsonify(result), status_code

@challenge_routes.get("/<int:challenge_id>")
@jwt_required()
def route_get_challenge(challenge_id):
    user_id = get_current_user_id()
    result, status = get_challenge(challenge_id, user_id)
    return jsonify(result), status

@challenge_routes.delete("/<int:challenge_id>")
@jwt_required()
def route_delete_challenge(challenge_id):
    user_id = get_current_user_id()
    result, status = delete_challenge(challenge_id, user_id)
    return jsonify(result), status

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

@challenge_routes.route("/invites/me", methods=["GET", "OPTIONS"])
@jwt_required()
def route_get_invites():
    """
    Hämta inbjudningar för inloggad användare
    """
    if request.method == "OPTIONS":
        return jsonify({}), 200
    
    try:
        user_id = get_current_user_id()
        print(f"Hämtar inbjudningar för användare {user_id}")
        return jsonify([]), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@challenge_routes.get("/users/<int:user_id>/challenges")
@jwt_required()
def route_get_user_challenges(user_id):
    """
    Hämta alla utmaningar för en specifik användare
    """
    try:
        # Hämta utmaningar där användaren är värd
        hosted_challenges = Challenge.query.filter_by(host_id=user_id).all()
        
        # Hämta utmaningar där användaren deltar
        participant_challenges = Challenge.query.join(
            ChallengeParticipant
        ).filter(
            ChallengeParticipant.user_id == user_id
        ).all()
        
        # Kombinera och ta bort dubletter
        all_challenges = list(set(hosted_challenges + participant_challenges))
        
        challenges_data = []
        for challenge in all_challenges:
            challenges_data.append({
                'id': challenge.id,
                'title': challenge.title,
                'description': challenge.description,
                'status': 'active' if challenge.score is None else 'completed',
                'start_at': challenge.start_at.isoformat() if challenge.start_at else None,
                'deadline_at': challenge.deadline_at.isoformat() if challenge.deadline_at else None,
                'host_id': challenge.host_id,
                'host_username': challenge.host.username,
                'is_host': challenge.host_id == user_id,
                'score': challenge.score,
                'completed_at': challenge.completed_at.isoformat() if challenge.completed_at else None
            })
        
        return jsonify({
            "challenges": challenges_data
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500