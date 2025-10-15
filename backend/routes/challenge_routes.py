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
    """Serialize Challenge to safe JSON med host + accepted participants."""

    from backend.models.user import User

    # Host-info
    host_user = User.query.get(c.host_id)
    host_data = None
    if host_user:
        host_data = {
            "id": host_user.id,
            "username": getattr(host_user, "username", None),
            "email": getattr(host_user, "email", None),
        }

    # Deltagare = accepted invites
    accepted_invites = [
        inv for inv in c.invites if inv.status == "accepted" and inv.invitee_id
    ]
    participants = []
    for inv in accepted_invites:
        if inv.invitee:
            participants.append({
                "id": inv.invitee.id,
                "username": getattr(inv.invitee, "username", None),
                "email": getattr(inv.invitee, "email", inv.invitee_email),
            })
        else:
            # Om ingen user ännu (t.ex. inbjuden via epost, men ej registrerad)
            participants.append({
                "id": None,
                "username": None,
                "email": inv.invitee_email,
            })

    return {
        "id": c.id,
        "title": c.title,
        "description": c.description,
        "start_at": c.start_at.isoformat() if c.start_at else None,
        "deadline_at": c.deadline_at.isoformat() if c.deadline_at else None,
        "host": host_data,
        "participants": participants,
        "score": c.score,
        "is_completed": c.score is not None,
        "completed_at": c.completed_at.isoformat() if c.completed_at else None,
        "created_at": c.created_at.isoformat() if c.created_at else None,
        "updated_at": c.updated_at.isoformat() if c.updated_at else None,
    }
def serialize_challenge(c: Challenge, full: bool = False) -> dict:
    from backend.models.user import User

    host_user = User.query.get(c.host_id)
    host_data = {
        "id": host_user.id if host_user else c.host_id,
        "username": host_user.username if host_user else None,
        "email": host_user.email if host_user else None,
    }

    participants = []
    for inv in c.invites:
        part = {
            "email": inv.invitee_email,
            "status": inv.status
        }
        if full and inv.invitee:
            part.update({
                "id": inv.invitee.id,
                "username": inv.invitee.username
            })
        participants.append(part)

    return {
        "id": c.id,
        "title": c.title,
        "description": c.description,
        "start_at": c.start_at.isoformat() if c.start_at else None,
        "deadline_at": c.deadline_at.isoformat() if c.deadline_at else None,
        "host": host_data,
        "participants": participants,
        "score": c.score,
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
    """Returnerar alla challenges där användaren är host eller accepterad invitee."""
    user_id = get_current_user_id()

    # 1️⃣ Hämta challenges där användaren är värd
    host_challenges = Challenge.query.filter_by(host_id=user_id)

    # 2️⃣ Hämta challenges där användaren är inbjuden och har tackat JA
    invited_challenges = (
        Challenge.query
        .join(ChallengeInvite, Challenge.id == ChallengeInvite.challenge_id)
        .filter(
            ChallengeInvite.invitee_id == user_id,
            ChallengeInvite.status == "accepted"
        )
    )

    # 3️⃣ Kombinera resultaten (distinct för att undvika dubbletter)
    all_challenges = host_challenges.union(invited_challenges).order_by(Challenge.created_at.desc()).all()

    return jsonify([_serialize_challenge(c) for c in all_challenges]), 200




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
    challenge = Challenge.query.get(challenge_id)

    if not challenge:
        return jsonify({"error": "Challenge not found"}), 404

    # Kontrollera att användaren är host eller accepterad deltagare
    is_host = challenge.host_id == user_id
    is_accepted_participant = any(
        inv.invitee_id == user_id and inv.status == "accepted"
        for inv in challenge.invites
    )

    if not (is_host or is_accepted_participant):
        return jsonify({"error": "Forbidden"}), 403

    # Serialisera **denna challenge** med full info
    return jsonify(serialize_challenge(challenge, full=True)), 200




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

@challenge_routes.get("/invites/me")
@jwt_required()
def get_my_challenge_invites():
    user_id = get_current_user_id()

    invites = (
        ChallengeInvite.query
        .filter_by(invitee_id=user_id, status="pending")  # 👈 lägg till detta filter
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
            "token": inv.token,
        })
    return jsonify(result), 200


@challenge_routes.patch("/invites/<string:token>")
@jwt_required()
def respond_to_challenge_invite(token: str):
    user_id = get_current_user_id()
    data = request.get_json(silent=True) or {}
    response = (data.get("response") or "").strip().lower()

    if response not in ("accept", "decline"):
        return jsonify({"error": "response must be 'accept' or 'decline'"}), 400

    invite = ChallengeInvite.query.filter_by(token=token).first()
    if not invite:
        return jsonify({"error": "Invite not found"}), 404

    # Kontrollera att användaren har rätt att svara
    if invite.invitee_id != user_id:
        return jsonify({"error": "Not allowed to respond to this invite"}), 403

    # Uppdatera status
    invite.status = "accepted" if response == "accept" else "declined"
    db.session.commit()

    return jsonify({
        "message": f"Invite {invite.status}",
        "invite": {
            "id": invite.id,
            "challenge_id": invite.challenge_id,
            "status": invite.status,
            "challenge_title": invite.challenge.title if invite.challenge else None,
        }
    }), 200

@challenge_routes.patch("/<int:challenge_id>")
@jwt_required()
def update_challenge(challenge_id: int):
    user_id = get_current_user_id()
    data = request.get_json(silent=True) or {}

    challenge = Challenge.query.get(challenge_id)
    if not challenge:
        return jsonify({"error": "Challenge not found"}), 404

    # ✅ Endast värden får uppdatera
    if challenge.host_id != user_id:
        return jsonify({"error": "Not allowed to edit this challenge"}), 403

    updated = False

    # === Uppdatera vanliga fält ===
    if "title" in data:
        new_title = (data.get("title") or "").strip()
        if not new_title:
            return jsonify({"error": "title cannot be empty"}), 400
        challenge.title = new_title
        updated = True

    if "description" in data:
        challenge.description = (data.get("description") or "").strip() or None
        updated = True

    if "start_at" in data:
        start_at = _parse_iso_utc(data.get("start_at"))
        if start_at:
            challenge.start_at = start_at
            updated = True

    if "deadline_at" in data:
        deadline_at = _parse_iso_utc(data.get("deadline_at"))
        if deadline_at:
            challenge.deadline_at = deadline_at
            updated = True

    # === Lägg till nya invites ===
    from backend.models.user import User  # för att undvika cirkulär import
    add_invites = data.get("add_invites") or []
    remove_invites = data.get("remove_invites") or []

    # Hantera tillägg
    for raw_email in add_invites:
        email = (raw_email or "").strip().lower()
        if not email:
            continue

        # Kolla om det redan finns en invite
        existing = ChallengeInvite.query.filter_by(
            challenge_id=challenge.id,
            invitee_email=email
        ).first()
        if existing:
            continue  # redan inbjuden

        # Skapa ny invite
        invite = ChallengeInvite(
            challenge_id=challenge.id,
            inviter_id=user_id,
            invitee_email=email,
            token=ChallengeInvite.new_token(),
        )

        # Koppla till befintlig användare (om någon)
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            invite.invitee_id = existing_user.id

        db.session.add(invite)
        updated = True

    # Hantera borttagning
    for raw_email in remove_invites:
        email = (raw_email or "").strip().lower()
        if not email:
            continue

        existing = ChallengeInvite.query.filter_by(
            challenge_id=challenge.id,
            invitee_email=email
        ).first()

        if existing:
            db.session.delete(existing)
            updated = True

    if not updated:
        return jsonify({"message": "No valid fields to update"}), 400

    db.session.commit()

    return jsonify({
        "message": "Challenge updated successfully",
        "challenge": _serialize_challenge(challenge)
    }), 200

@challenge_routes.delete("/<int:challenge_id>")
@jwt_required()
def delete_challenge(challenge_id: int):
    user_id = get_current_user_id()

    challenge = Challenge.query.get(challenge_id)
    if not challenge:
        return jsonify({"error": "Challenge not found"}), 404

    # Endast host får ta bort sin challenge
    if challenge.host_id != user_id:
        return jsonify({"error": "Not allowed to delete this challenge"}), 403

    db.session.delete(challenge)
    db.session.commit()

    return jsonify({
        "message": f"Challenge '{challenge.title}' deleted successfully",
        "id": challenge_id
    }), 200
