from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from backend.config.db import db
from backend.models.challenge import Challenge
from datetime import datetime, timezone
import random

challenge_routes = Blueprint("challenge_routes", __name__)

# Helper function to safely parse ISO strings (optional)
def _parse_iso_utc(s: str | None):
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None

# Serialize challenge for JSON responses
def _serialize_challenge(challenge: Challenge):
    return {
        "id": challenge.id,
        "title": challenge.title,
        "todo": challenge.todo,
        "host_id": challenge.host_id,
        "start_date": challenge.start_date.isoformat() if challenge.start_date else None,
        "duration": challenge.duration,
        "span": challenge.span,
        "score": challenge.score,
        "status": challenge.status,
        "completed_at": challenge.completed_at.isoformat() if challenge.completed_at else None,
        "created_at": challenge.created_at.isoformat() if challenge.created_at else None,
    }

# ------------------- ROUTES -------------------

# Create a new challenge
@challenge_routes.post("/challenges")
@jwt_required()
def create_challenge():
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}

    new_challenge = Challenge(
        title=data.get("title"),
        todo=data.get("todo"),
        start_date=_parse_iso_utc(data.get("start_date")),
        duration=data.get("duration"),
        span=data.get("span"),
        host_id=user_id,
        created_at=datetime.now(timezone.utc),
        status="active"
    )

    db.session.add(new_challenge)
    db.session.commit()

    return jsonify(_serialize_challenge(new_challenge)), 201


# List all challenges for the logged-in user
@challenge_routes.get("/challenges")
@jwt_required()
def list_challenges():
    user_id = int(get_jwt_identity())
    challenges = Challenge.query.filter_by(host_id=user_id).all()
    return jsonify([_serialize_challenge(ch) for ch in challenges]), 200


# Get a specific challenge by ID
@challenge_routes.get("/challenges/<int:challenge_id>")
@jwt_required()
def get_challenge(challenge_id: int):
    user_id = int(get_jwt_identity())
    ch = db.session.get(Challenge, challenge_id)
    if not ch:
        return jsonify({"error": "Challenge not found"}), 404
    if ch.host_id != user_id:
        return jsonify({"error": "Forbidden"}), 403
    return jsonify(_serialize_challenge(ch)), 200


# Mark challenge as complete
@challenge_routes.patch("/challenges/<int:challenge_id>/complete")
@jwt_required()
def complete_challenge(challenge_id: int):
    user_id = int(get_jwt_identity())
    ch = db.session.get(Challenge, challenge_id)

    if not ch:
        return jsonify({"error": "Challenge not found"}), 404
    if ch.host_id != user_id:
        return jsonify({"error": "Forbidden"}), 403
    if ch.status == "completed":
        return jsonify({"error": "Challenge already completed"}), 409

    # Mark as completed
    ch.status = "completed"
    ch.score = random.randint(1, 50)
    ch.completed_at = datetime.now(timezone.utc)
    db.session.commit()

    return jsonify({
        "message": "Challenge marked as completed",
        "challenge": _serialize_challenge(ch)
    }), 200
