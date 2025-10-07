# backend/routes/challenge_routes.py
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from backend.config.db import db
from backend.models.challenge import Challenge, ChallengeInvite
from datetime import datetime, timezone
import random

challenge_routes = Blueprint("challenge_routes", __name__)

def _parse_iso_utc(s: str | None):
    """
    Parse ISO datetime string to aware UTC datetime.
    Accepts '...Z' and naive inputs (assumes UTC).
    Returns None if input is empty/invalid.
    """
    if not s:
        return None
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None

def _serialize_challenge(c: Challenge) -> dict:
    """Serialize Challenge to safe JSON."""
    return {
        "id": c.id,
        "title": c.title,
        "description": c.description,
        "start_at": c.start_at.isoformat() if c.start_at else None,
        "deadline_at": c.deadline_at.isoformat() if c.deadline_at else None,
        "host_id": c.host_id,
        "score": c.score,  # null until completion
        "created_at": c.created_at.isoformat() if c.created_at else None,
        "updated_at": c.updated_at.isoformat() if c.updated_at else None,
    }

@challenge_routes.post("/challenges")
@jwt_required(locations=["cookies"])
def create_challenge():
    """
    Body JSON:
    {
    "title": "Simma 500m",               # required
    "description": "Swim 500m",          # optional
    "start_at": "2025-10-07T10:00:00Z",  # optional (defaults to now)
    "deadline_at": "2025-10-14T21:59:59Z", # optional
    "invite_emails": ["a@b.com","c@d.com"] # optional
    }
    """
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}

    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "title is required"}), 400

    description = (data.get("description") or "").strip() or None
    start_at = _parse_iso_utc(data.get("start_at")) or datetime.now(timezone.utc)
    deadline_at = _parse_iso_utc(data.get("deadline_at"))
    invite_emails = data.get("invite_emails") or []

    # Create challenge
    challenge = Challenge(
        title=title,
        description=description,
        start_at=start_at,
        deadline_at=deadline_at,
        host_id=user_id,
    )
    db.session.add(challenge)

    # Create invite rows (no email sent yet)
    invite_tokens = []
    for raw in invite_emails:
        email = (raw or "").strip()
        if not email:
            continue
        inv = ChallengeInvite(
            challenge=challenge,
            inviter_id=user_id,
            invitee_email=email,
            token=ChallengeInvite.new_token(),
        )
        db.session.add(inv)
        invite_tokens.append({"email": email, "token": inv.token})

    db.session.commit()

    return jsonify({
        "challenge": _serialize_challenge(challenge),
        "invites": invite_tokens  # temporary: to verify flow before email
    }), 201

@challenge_routes.get("/challenges")
@jwt_required(locations=["cookies"])
def list_my_challenges():
    """Return challenges created by current user (host)."""
    user_id = int(get_jwt_identity())
    rows = (Challenge.query
            .filter_by(host_id=user_id)
            .order_by(Challenge.created_at.desc())
            .all())
    return jsonify([_serialize_challenge(c) for c in rows]), 200



@challenge_routes.patch("/challenges/<int:challenge_id>/complete")
@jwt_required(locations=["cookies"])
def complete_challenge(challenge_id: int):
    """
    Mark a challenge as completed by its host.
    First call sets a random score [1, 50]; later calls return 409.
    """
    user_id = int(get_jwt_identity())

    # Find challenge
    challenge = Challenge.query.get(challenge_id)
    if not challenge:
        return jsonify({"error": "Challenge not found"}), 404

    # Only the host can complete (adjust later if participants)
    if challenge.host_id != user_id:
        return jsonify({"error": "Not allowed to complete this challenge"}), 403

    # Already completed?
    if challenge.score is not None:
        return jsonify({
            "error": "Challenge already completed",
            "challenge": _serialize_challenge(challenge)
        }), 409

    # RNG 1–50 exactly once
    challenge.score = random.randint(1, 50)
    db.session.commit()

    return jsonify({
        "message": "Challenge completed",
        "challenge": _serialize_challenge(challenge)
    }), 200


@challenge_routes.get("/challenges/<int:challenge_id>")
@jwt_required(locations=["cookies"])
def get_challenge(challenge_id: int):
    user_id = int(get_jwt_identity())
    ch = Challenge.query.get(challenge_id)
    if not ch:
        return jsonify({"error": "Challenge not found"}), 404
    if ch.host_id != user_id:
        return jsonify({"error": "Forbidden"}), 403
    return jsonify(_serialize_challenge(ch)), 200
