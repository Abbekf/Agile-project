from flask import jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func
from backend.config.db import db
from backend.models.challenge_participants import ChallengeParticipant
from backend.models.challenge import Challenge

@jwt_required()
def get_my_stats():
    user_id = get_jwt_identity()

    # Totalt antal deltaganden (exkl. 'left')
    total = db.session.query(func.count(ChallengeParticipant.challenge_id)).filter(
        ChallengeParticipant.user_id == user_id,
        ChallengeParticipant.status != "left"  # samma som i list_participants
    ).scalar()

    # Klara: antingen explicit result='done' ELLER status i {'done','completed'}
    completed = db.session.query(func.count(ChallengeParticipant.challenge_id)).filter(
        ChallengeParticipant.user_id == user_id,
        (
            (func.lower(ChallengeParticipant.result) == "done") |
            (ChallengeParticipant.status.in_(["done", "completed"]))
        )
    ).scalar()

    # Misslyckade: result='did_not_pass'
    failed = db.session.query(func.count(ChallengeParticipant.challenge_id)).filter(
        ChallengeParticipant.user_id == user_id,
        func.lower(ChallengeParticipant.result) == "did_not_pass"
    ).scalar()

    # Poäng: summera Challenge.score för alla klara deltaganden
    total_points = db.session.query(
        func.coalesce(func.sum(Challenge.score), 0)
    ).join(
        Challenge, Challenge.id == ChallengeParticipant.challenge_id
    ).filter(
        ChallengeParticipant.user_id == user_id,
        (
            (func.lower(ChallengeParticipant.result) == "done") |
            (ChallengeParticipant.status.in_(["done", "completed"]))
        )
    ).scalar()

    return jsonify({
        "total_challenges": int(total or 0),
        "completed": int(completed or 0),
        "failed": int(failed or 0),
        "total_points": int(total_points or 0),
    }), 200
