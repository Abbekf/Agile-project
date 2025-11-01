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
from datetime import timezone

challenge_routes = Blueprint("challenge_routes", __name__)

import hashlib, random

def _rng_points_for_participation(challenge_id: int, user_id: int, low: int = 1, high: int = 20) -> int:
    """
    Deterministisk RNG: samma poäng för samma (challenge_id, user_id).
    Ingen DB-lagring krävs.
    """
    seed_str = f"{challenge_id}:{user_id}"
    h = hashlib.sha256(seed_str.encode("utf-8")).hexdigest()
    seed = int(h[:16], 16)  # använd en bit av hashen som seed
    rng = random.Random(seed)
    return rng.randint(low, high)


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
# -----------------------------------------------------------
# Hämta inbjudningar för inloggad användare
# -----------------------------------------------------------
@challenge_routes.route("/invites/me", methods=["GET", "OPTIONS"])
@jwt_required()
def route_get_invites():
    """
    Hämta inbjudningar för inloggad användare
    """
    if request.method == "OPTIONS":
        # Returnera tomt svar för preflight request
        return jsonify({}), 200
    
    try:
        user_id = get_current_user_id()
        
        # Temporärt - returnera tom lista
        # Senare kan du implementera riktig inbjudningslogik här
        print(f"Hämtar inbjudningar för användare {user_id}")
        return jsonify([]), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500
# -----------------------------------------------------------
# Hämta användares utmaningar
# -----------------------------------------------------------
from sqlalchemy import and_, or_
from flask import jsonify

@challenge_routes.get("/users/<int:user_id>/challenges")
@jwt_required()
def route_get_user_challenges(user_id):
    """
    Returnerar alla utmaningar där användaren är värd eller deltagare.
    Inkluderar ChallengeParticipant-status/resultat för just den användaren.
    """
    try:
        # Outer join så att vi får med värdskap OCH (om finns) raden i participation-tabellen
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
                    Challenge.host_id == user_id,            # användaren är värd
                    ChallengeParticipant.user_id == user_id  # användaren deltar
                )
            )
            .all()
        )

        # Deduplicera per challenge_id (om man råkar vara både värd & deltagare)
        by_id = {}
        for ch, cp in rows:
            is_host = (ch.host_id == user_id)

            # Visningsstatus: basera i första hand på participation/resultat
            if cp and cp.result == "done":
                display_status = "done"
            elif cp and cp.result == "did_not_pass":
                display_status = "did_not_pass"
            elif cp and cp.status:
                display_status = cp.status
            else:
                # fallback om ni har ett statusfält på Challenge; annars "active"
                display_status = getattr(ch, "status", None) or "active"

            # --- Poänglogik per person 
            if cp and cp.result == "done":
                user_points = _rng_points_for_participation(ch.id, user_id)
            else:
                user_points = 0  # eller None om du vill visa '-' i frontend
            # --- slut poänglogik ---

            payload = {
                "id": ch.id,
                "title": ch.title,
                "description": ch.description,
                "host_id": ch.host_id,
                "host_username": ch.host.username if hasattr(ch, "host") else None,
                "is_host": is_host,
                "status": display_status,  # <- frontenden använder labelFor(row)

                # Datum – skydda mot None
                "start_at": ch.start_at.isoformat() if getattr(ch, "start_at", None) else None,
                "deadline_at": ch.deadline_at.isoformat() if getattr(ch, "deadline_at", None) else None,
                "completed_at": ch.completed_at.isoformat() if getattr(ch, "completed_at", None) else None,

                # Assoc-data (kan vara None om man bara är värd)
                "participant_status": cp.status if cp else None,
                "participant_result": cp.result if cp else None,
                "participant_completed_at": cp.completed_at.isoformat() if (cp and cp.completed_at) else None,

                # Poäng – om ni har fält
                "score": user_points,

            }

            # Om vi redan har en rad för samma challenge: föredra den som har cp-data
            if ch.id not in by_id or (cp and by_id[ch.id].get("participant_result") is None):
                by_id[ch.id] = payload

        return jsonify({"challenges": list(by_id.values())}), 200

    except Exception as e:
        # Hjälp vid debug
        print("route_get_user_challenges error:", e)
        return jsonify({"error": str(e)}), 500

from sqlalchemy import or_

@challenge_routes.get("/leaderboard/top5")
@jwt_required()
def route_leaderboard_top5():
    from backend.models.user import User
    from backend.models.challenge_participants import ChallengeParticipant
    from backend.config.db import db

    # Hämta alla participation som är klara (stöd för både 'result' och 'status')
    rows = (
        db.session.query(ChallengeParticipant)
        .filter(
            or_(
                ChallengeParticipant.result == "done",
                ChallengeParticipant.status == "done",
            )
        )
        .all()
    )

    totals = {}
    for cp in rows:
        pts = _rng_points_for_participation(cp.challenge_id, cp.user_id)  # 1–50 hos dig
        totals[cp.user_id] = totals.get(cp.user_id, 0) + pts

    user_ids = list(totals.keys())
    if not user_ids:
        return jsonify({"top": []}), 200

    users = User.query.filter(User.id.in_(user_ids)).all()
    name_by_id = {u.id: getattr(u, "username", f"user-{u.id}") for u in users}

    top = sorted(
        ({"username": name_by_id.get(uid, str(uid)), "points": pts}
        for uid, pts in totals.items()),
        key=lambda x: x["points"], reverse=True
    )[:5]

    return jsonify({"top": top}), 200
