# backend/controllers/challenge_controller.py

from datetime import datetime, timezone
from backend.config.db import db
from backend.models.challenge import Challenge
from backend.models.challenge_participants import ChallengeParticipant
import random

def _parse_iso_utc(s: str | None):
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


def serialize_challenge(c: Challenge) -> dict:
    from backend.models.user import User

    host_user = User.query.get(c.host_id)
    host_data = {
        "id": host_user.id if host_user else c.host_id,
        "username": getattr(host_user, "username", None),
        "email": getattr(host_user, "email", None),
    }

    participants = [
        {
            "id": p.user.id,
            "username": getattr(p.user, "username", None),
            "email": getattr(p.user, "email", None),
            "status": p.status,
            "result": p.result,
            "joined_at": p.joined_at.isoformat() if p.joined_at else None,
            "completed_at": p.completed_at.isoformat() if p.completed_at else None
        }
        for p in c.participants
    ]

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


# ==========================
# CONTROLLER-FUNKTIONER
# ==========================

def create_challenge(data, user_id):
    title = (data.get("title") or "").strip()
    if not title:
        return {"error": "title is required"}, 400

    description = (data.get("description") or "").strip() or None
    start_at = _parse_iso_utc(data.get("start_at")) or datetime.now(timezone.utc)
    deadline_at = _parse_iso_utc(data.get("deadline_at"))

    challenge = Challenge(
        title=title,
        description=description,
        start_at=start_at,
        deadline_at=deadline_at,
        host_id=user_id,
    )
    db.session.add(challenge)
    db.session.flush()  # ← LÄGG TILL DENNA FÖR ATT FÅ challenge.id
    
    # ✅ LÄGG TILL ADMIN SOM DELTAGARE I SIN EGNA CHALLENGE
    admin_participant = ChallengeParticipant(
        challenge_id=challenge.id,
        user_id=user_id,
        status="joined",
        result=None
    )
    db.session.add(admin_participant)
    
    db.session.commit()
    return {"challenge": serialize_challenge(challenge)}, 201


from datetime import datetime, timezone

def list_user_challenges(user_id):
    """
    Hämtar alla challenges där användaren:
    - är host, ELLER
    - är deltagare med status 'joined'
    Sätter automatiskt result = "did_not_pass" för deltagare som inte klarat utmaningen efter deadline.
    """

    # 1️⃣ Hämta alla där användaren är värd
    host_challenges = Challenge.query.filter_by(host_id=user_id)

    # 2️⃣ Hämta alla där användaren är deltagare med status 'joined'
    participant_challenges = (
        Challenge.query
        .join(ChallengeParticipant, Challenge.id == ChallengeParticipant.challenge_id)
        .filter(
            ChallengeParticipant.user_id == user_id,
            ChallengeParticipant.status == "joined",
        )
    )

    # 3️⃣ Kombinera alla och sortera efter skapelsedatum
    all_challenges = (
        host_challenges
        .union(participant_challenges)
        .order_by(Challenge.created_at.desc())
        .all()
    )

    # 4️⃣ Kontrollera deadline och uppdatera result
    now = datetime.now(timezone.utc)

    for challenge in all_challenges:
        deadline = challenge.deadline_at
        if deadline is not None:
            # Säkerställ att deadline är offset-aware
            if deadline.tzinfo is None:
                deadline = deadline.replace(tzinfo=timezone.utc)

            if deadline < now:
                for participant in challenge.participants:
                    if participant.status == "joined" and participant.result is None:
                        participant.result = "did_not_pass"
                db.session.commit()

    # 5️⃣ Serialisera och returnera
    return [serialize_challenge(c) for c in all_challenges], 200





def join_challenge(challenge_id, user_id):
    challenge = Challenge.query.get(challenge_id)
    if not challenge:
        return {"error": "Challenge not found"}, 404

    existing = ChallengeParticipant.query.filter_by(
        challenge_id=challenge_id,
        user_id=user_id
    ).first()

    if existing:
        if existing.status == "left":
            # Tillåt att användaren går med igen om de tidigare lämnat
            existing.status = "joined"
            existing.result = None
            existing.joined_at = datetime.now(timezone.utc)
            db.session.commit()
            return {"message": "Rejoined challenge", "status": existing.status}, 200

        return {"message": "Already joined", "status": existing.status}, 200

    # Ny deltagare
    participant = ChallengeParticipant(
        challenge_id=challenge_id,
        user_id=user_id,
        status="joined",
        result=None
    )
    db.session.add(participant)
    db.session.commit()
    return {"message": "Joined challenge", "challenge": serialize_challenge(challenge)}, 200



def leave_challenge(challenge_id, user_id):
    participant = ChallengeParticipant.query.filter_by(
        challenge_id=challenge_id,
        user_id=user_id
    ).first()

    if not participant:
        return {"error": "Not part of this challenge"}, 404

    if participant.status == "left":
        return {"message": "Already left"}, 200

    participant.status = "left"
    db.session.commit()
    return {"message": "Left challenge", "status": "left"}, 200



def complete_challenge(challenge_id, user_id):
    """
    Markera användarens eget deltagande som 'done'.
    Endast deltagare med status 'joined' kan göra detta.
    """
    # Hämta deltagaren i challenge
    participant = ChallengeParticipant.query.filter_by(
        challenge_id=challenge_id,
        user_id=user_id,
        status="joined"
    ).first()

    if not participant:
        return {"error": "Not part of this challenge or already left"}, 404

    if participant.result == "done":
        return {"message": "Already completed"}, 200

    participant.result = "done"
    participant.status = "done"
    participant.completed_at = datetime.now(timezone.utc)
    db.session.commit()

    return {
        "message": "Your participation marked as done",
        "participant": {
            "id": participant.user_id,
            "challenge_id": participant.challenge_id,
            "status": participant.status,
            "result": participant.result,
            "completed_at": participant.completed_at.isoformat()
        }
    }, 200

def mark_did_not_pass(challenge_id, user_id):
    """
    Markera användarens eget deltagande som 'did_not_pass'.
    Endast deltagare med status 'joined' kan göra detta.
    """
    # Hämta deltagaren i challenge
    participant = ChallengeParticipant.query.filter_by(
        challenge_id=challenge_id,
        user_id=user_id,
        status="joined"
    ).first()

    if not participant:
        return {"error": "Not part of this challenge or already left"}, 404

    if participant.result == "did_not_pass":
        return {"message": "Already marked as did_not_pass"}, 200

    participant.result = "did_not_pass"
    participant.completed_at = datetime.now(timezone.utc)
    db.session.commit()

    return {
        "message": "Your participation marked as did_not_pass",
        "participant": {
            "id": participant.user_id,
            "challenge_id": participant.challenge_id,
            "status": participant.status,
            "result": participant.result,
            "completed_at": participant.completed_at.isoformat()
        }
    }, 200



def get_challenge(challenge_id, user_id):
    challenge = Challenge.query.get(challenge_id)
    if not challenge:
        return {"error": "Challenge not found"}, 404

    is_host = challenge.host_id == user_id
    is_participant = any(p.user_id == user_id for p in challenge.participants)
    if not (is_host or is_participant):
        return {"error": "Forbidden"}, 403

    return serialize_challenge(challenge), 200


def delete_challenge(challenge_id, user_id):
    challenge = Challenge.query.get(challenge_id)
    if not challenge:
        return {"error": "Challenge not found"}, 404
    if challenge.host_id != user_id:
        return {"error": "Not allowed"}, 403

    db.session.delete(challenge)
    db.session.commit()
    return {"message": "Challenge deleted", "id": challenge_id}, 200

def list_all_challenges():
    """
    Returnerar alla challenges i databasen oavsett host/deltagare
    """
    all_challenges = Challenge.query.order_by(Challenge.created_at.desc()).all()
    return [serialize_challenge(c) for c in all_challenges], 200

def update_challenge(challenge_id, user_id, data):
    """
    Uppdaterar en challenge. Endast host kan uppdatera.
    """
    challenge = Challenge.query.get(challenge_id)
    if not challenge:
        return {"error": "Challenge not found"}, 404

    if challenge.host_id != user_id:
        return {"error": "Not allowed to edit this challenge"}, 403

        # Kontrollera antal aktiva deltagare (exkludera 'left')
    active_participants = ChallengeParticipant.query.filter(
        ChallengeParticipant.challenge_id == challenge_id,
        ChallengeParticipant.status != "left"
    ).count()

    if active_participants > 0:
        return {"error": "Cannot update a challenge with active participants"}, 403

    updated = False

    # === Uppdatera vanliga fält ===
    if "title" in data:
        new_title = (data.get("title") or "").strip()
        if not new_title:
            return {"error": "title cannot be empty"}, 400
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

    if not updated:
        return {"message": "No valid fields to update"}, 400

    db.session.commit()
    return {"message": "Challenge updated successfully", "challenge": serialize_challenge(challenge)}, 200

def complete_participation(challenge_id, user_id):
    """
    Markera en deltagare som 'completed' i en challenge utan att ta bort dem
    """
    participant = ChallengeParticipant.query.filter_by(
        challenge_id=challenge_id, user_id=user_id
    ).first()
    if not participant:
        return {"error": "Not part of this challenge"}, 404

    if participant.status == "completed":
        return {"message": "Already completed"}, 200

    participant.status = "completed"
    participant.completed_at = datetime.now(timezone.utc)
    db.session.commit()
    return {
        "message": "Challenge participation marked as completed",
        "participant": {
            "id": participant.user_id,
            "challenge_id": participant.challenge_id,
            "status": participant.status,
            "completed_at": participant.completed_at.isoformat()
        }
    }, 200

def list_participants(challenge_id):
    """
    Returnerar alla deltagare som gått med i challengen,
    exkluderar endast de som lämnat ('left') och exkluderar värden (host).
    """
    challenge = Challenge.query.get(challenge_id)
    if not challenge:
        return {"error": "Challenge not found"}, 404

    host_id = challenge.host_id

    participants = [
        {
            "id": p.user.id,
            "username": getattr(p.user, "username", None),
            "status": p.status,
            "result": p.result
        }
        for p in challenge.participants
        if p.status != "left" and p.user_id != host_id  # ⬅ exkludera 'left' och värden
    ]

    return {
        "challenge_id": challenge_id,
        "total_participants": len(participants),
        "participants": participants
    }, 200


def count_participants(challenge_id):
    """
    Räknar deltagare som inte lämnat ('left') och exkluderar värden (host).
    """
    challenge = Challenge.query.get(challenge_id)
    if not challenge:
        return {"error": "Challenge not found"}, 404

    total = ChallengeParticipant.query.filter(
        ChallengeParticipant.challenge_id == challenge_id,
        ChallengeParticipant.status != "left",
        ChallengeParticipant.user_id != challenge.host_id   # ⬅ exkludera host
    ).count()

    return {"challenge_id": challenge_id, "total_participants": total}, 200
