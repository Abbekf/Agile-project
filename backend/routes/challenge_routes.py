# backend/routes/challenge_routes.py
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from backend.config.db import db
from backend.models.challenge import Challenge, ChallengeInvite
from datetime import datetime, timezone
from backend.utils.auth import get_current_user_id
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
        "is_completed": c.score is not None,
        "completed_at": c.completed_at.isoformat() if c.completed_at else None,
        "created_at": c.created_at.isoformat() if c.created_at else None,
        "updated_at": c.updated_at.isoformat() if c.updated_at else None,
    }

@challenge_routes.post("/challenges")
@jwt_required()
def create_challenge():
    """
    Body JSON:
    {
    "title": "Simma 500m",
    "description": "Swim 500m",
    "start_at": "2025-10-07T10:00:00Z",
    "deadline_at": "2025-10-14T21:59:59Z",
    "invite_emails": ["a@b.com","c@d.com"]
    }
    """
    user_id = get_current_user_id()
    data = request.get_json(silent=True) or {}

    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "title is required"}), 400

    description = (data.get("description") or "").strip() or None
    start_at = _parse_iso_utc(data.get("start_at")) or datetime.now(timezone.utc)
    deadline_at = _parse_iso_utc(data.get("deadline_at"))
    invite_emails = data.get("invite_emails") or []

    # Skapa challenge
    challenge = Challenge(
        title=title,
        description=description,
        start_at=start_at,
        deadline_at=deadline_at,
        host_id=user_id,
    )
    db.session.add(challenge)
    db.session.flush()  # så att challenge.id finns innan invites

    from backend.models.user import User
    invite_tokens = []

    for raw_email in invite_emails:
        email = (raw_email or "").strip()
        if not email:
            continue

        invite = ChallengeInvite(
            challenge_id=challenge.id,
            inviter_id=user_id,
            invitee_email=email,
            token=ChallengeInvite.new_token(),
        )

        # Koppla till befintlig användare om den finns
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            invite.invitee_id = existing_user.id
            print(f"✅ Invite kopplad till användare {existing_user.id}")

        db.session.add(invite)
        invite_tokens.append({"email": email, "token": invite.token})

    db.session.commit()

    return jsonify({
        "challenge": _serialize_challenge(challenge),
        "invites": invite_tokens
    }), 201


@challenge_routes.get("/challenges")
@jwt_required()
def list_my_challenges():
    """Return challenges created by current user (host)."""
    user_id = get_current_user_id()
    rows = (Challenge.query
            .filter_by(host_id=user_id)
            .order_by(Challenge.created_at.desc())
            .all())
    return jsonify([_serialize_challenge(c) for c in rows]), 200



@challenge_routes.patch("/challenges/<int:challenge_id>/complete")
@jwt_required()
def complete_challenge(challenge_id: int):
    user_id = get_current_user_id()
    challenge = Challenge.query.get(challenge_id)
    if not challenge:
        return jsonify({"error": "Challenge not found"}), 404
    if challenge.host_id != user_id:
        return jsonify({"error": "Not allowed to complete this challenge"}), 403

    # If already completed: return 200 with current state (idempotent)
    if challenge.score is not None:
        return jsonify({
            "message": "Already completed",
            "challenge": _serialize_challenge(challenge)
        }), 200

    # First time: set score and completed_at
    challenge.score = random.randint(1, 50)
    challenge.completed_at = datetime.now(timezone.utc)  # NEW
    db.session.commit()

    return jsonify({
        "message": "Challenge completed",
        "challenge": _serialize_challenge(challenge)
    }), 200



@challenge_routes.get("/challenges/<int:challenge_id>")
@jwt_required()
def get_challenge(challenge_id: int):
    user_id = get_current_user_id()
    ch = Challenge.query.get(challenge_id)
    if not ch:
        return jsonify({"error": "Challenge not found"}), 404
    if ch.host_id != user_id:
        return jsonify({"error": "Forbidden"}), 403
    return jsonify(_serialize_challenge(ch)), 200

def create_challenge_invite(db, inviter_id: int, challenge_id: int, invitee_email: str):
    token = ChallengeInvite.new_token()

    invite = ChallengeInvite(
        challenge_id=challenge_id,
        inviter_id=inviter_id,
        invitee_email=invitee_email,
        token=token,
    )

    # 🔍 Kolla om det redan finns en användare med denna e-post
    from backend.models.user import User
    existing_user = db.query(User).filter(User.email == invitee_email).first()
    if existing_user:
        invite.invitee_id = existing_user.id
        print(f"✅ Kopplade invite till befintlig användare {existing_user.id}")

    db.add(invite)
    db.commit()
    db.refresh(invite)

    return invite

@challenge_routes.get("/challenges/invites/me")
@jwt_required()
def get_my_challenge_invites():
    """
    Hämtar alla inbjudningar som är kopplade till den inloggade användaren (invitee_id).
    Returnerar även grundinfo om själva utmaningen.
    """
    user_id = get_current_user_id()

    invites = (
        ChallengeInvite.query
        .filter_by(invitee_id=user_id)
        .order_by(ChallengeInvite.created_at.desc())
        .all()
    )

    result = []
    for inv in invites:
        result.append({
            "id": inv.id,
            "challenge_id": inv.challenge_id,
            "challenge_title": inv.challenge.title if inv.challenge else None,
            "challenge_description": inv.challenge.description if inv.challenge else None,
            "status": inv.status,
            "inviter_id": inv.inviter_id,
            "inviter_email": inv.inviter.email if inv.inviter else None,
            "invitee_email": inv.invitee_email,
            "created_at": inv.created_at.isoformat() if inv.created_at else None,
            "expires_at": inv.expires_at.isoformat() if inv.expires_at else None,
            "token": inv.token,  # kan tas bort i produktion
        })

    return jsonify(result), 200
