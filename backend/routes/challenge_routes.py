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
from backend.config.db import db
from backend.models.challenge import Challenge  
from backend.models.challenge_participants import ChallengeParticipant 
from sqlalchemy import and_, or_
import os, hashlib, random

challenge_routes = Blueprint("challenge_routes", __name__)

_SALT = os.getenv("CHALLENGE_POINTS_SALT", "static-salt-change-me")

def _rng_points_for_challenge(challenge_id: int, low: int = 1, high: int = 50) -> int:
    """
    Deterministic RNG per challenge:
    Alla som klarar samma challenge får samma poäng.
    Ingen DB-lagring krävs.
    """
    seed_str = f"{_SALT}:{challenge_id}"
    h = hashlib.sha256(seed_str.encode("utf-8")).hexdigest()
    seed = int(h[:16], 16)
    rng = random.Random(seed)
    return rng.randint(low, high)


# -----------------------------
# Challenge CRUD & actions
# -----------------------------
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
    # Lägg till poäng per deltagare
    for ch in result:
        for p in ch.get("participants", []):
            if p.get("result") == "done":
                p["score"] = _rng_points_for_challenge(ch["id"])
            else:
                p["score"] = 0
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

@challenge_routes.patch("/<int:challenge_id>/complete")
@jwt_required()
def route_complete_challenge(challenge_id):
    user_id = get_current_user_id()
    result, status = complete_challenge(challenge_id, user_id)
    return jsonify(result), status

@challenge_routes.route("/<int:challenge_id>/did_not_pass", methods=["PATCH"])
@jwt_required()
def mark_did_not_pass_route(challenge_id):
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
    result, status = list_all_challenges()
    return jsonify(result), status

@challenge_routes.patch("/<int:challenge_id>")
@jwt_required()
def route_update_challenge(challenge_id):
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

# -----------------------------
# Invitations
# -----------------------------
@challenge_routes.route("/invites/me", methods=["GET", "OPTIONS"])
@jwt_required()
def route_get_invites():
    if request.method == "OPTIONS":
        return jsonify({}), 200
    try:
        user_id = get_current_user_id()
        return jsonify([]), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# -----------------------------
# User-specific challenges
# -----------------------------
@challenge_routes.get("/users/<int:user_id>/challenges")
@jwt_required()
def route_get_user_challenges(user_id):
    try:
        rows = (
            db.session.query(Challenge, ChallengeParticipant)
            .outerjoin(
                ChallengeParticipant,
                and_(
                    ChallengeParticipant.challenge_id == Challenge.id,
                    ChallengeParticipant.user_id == user_id,
                )
            )
            .filter(
                or_(
                    Challenge.host_id == user_id,
                    ChallengeParticipant.user_id == user_id
                )
            )
            .all()
        )

        by_id = {}
        for ch, cp in rows:
            is_host = (ch.host_id == user_id)
            if cp and cp.result == "done":
                display_status = "done"
                user_points = _rng_points_for_challenge(ch.id)
            elif cp and cp.result == "did_not_pass":
                display_status = "did_not_pass"
                user_points = 0
            elif cp and cp.status:
                display_status = cp.status
                user_points = 0
            else:
                display_status = getattr(ch, "status", "active")
                user_points = 0

            payload = {
                "id": ch.id,
                "title": ch.title,
                "description": ch.description,
                "host_id": ch.host_id,
                "host_username": ch.host.username if hasattr(ch, "host") else None,
                "is_host": is_host,
                "status": display_status,
                "start_at": ch.start_at.isoformat() if getattr(ch, "start_at", None) else None,
                "deadline_at": ch.deadline_at.isoformat() if getattr(ch, "deadline_at", None) else None,
                "completed_at": ch.completed_at.isoformat() if getattr(ch, "completed_at", None) else None,
                "participant_status": cp.status if cp else None,
                "participant_result": cp.result if cp else None,
                "participant_completed_at": cp.completed_at.isoformat() if (cp and cp.completed_at) else None,
                "score": user_points,
            }

            if ch.id not in by_id or (cp and by_id[ch.id].get("participant_result") is None):
                by_id[ch.id] = payload

        return jsonify({"challenges": list(by_id.values())}), 200

    except Exception as e:
        print("route_get_user_challenges error:", e)
        return jsonify({"error": str(e)}), 500

# -----------------------------
# Leaderboard
# -----------------------------
@challenge_routes.get("/leaderboard/top5")
@jwt_required()
def route_leaderboard_top5():
    from backend.models.user import User
    rows = db.session.query(ChallengeParticipant).filter(
        or_(
            ChallengeParticipant.result == "done",
            ChallengeParticipant.status == "done",
        )
    ).all()

    totals = {}
    for cp in rows:
        totals[cp.user_id] = totals.get(cp.user_id, 0) + _rng_points_for_challenge(cp.challenge_id)

    if not totals:
        return jsonify({"top": []}), 200

    users = User.query.filter(User.id.in_(totals.keys())).all()
    name_by_id = {u.id: getattr(u, "username", f"user-{u.id}") for u in users}

    top = sorted(
        ({"username": name_by_id.get(uid, str(uid)), "points": pts} for uid, pts in totals.items()),
        key=lambda x: x["points"], reverse=True
    )[:5]

    return jsonify({"top": top}), 200
