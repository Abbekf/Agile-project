# backend/models/challenge_participant.py
from backend.config.db import db
from datetime import datetime, timezone

class ChallengeParticipant(db.Model):
    __tablename__ = "challenge_participants"

    id = db.Column(db.Integer, primary_key=True)
    challenge_id = db.Column(db.Integer, db.ForeignKey('challenges.id'),
                            nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'),
                        nullable=False, index=True)

    # Status = deltagarens nuvarande tillstånd i utmaningen
    status = db.Column(
        db.String(20),
        nullable=False,
        default="joined"
    )  # "joined" | "left"

    # Result = slutresultatet efter challenge
    result = db.Column(
        db.String(20),
        nullable=True
    )  # "done" | "active" | "did_not_pass" | "done" | None

    joined_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    completed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    challenge = db.relationship('Challenge', back_populates='participants')
    user = db.relationship('User', backref='challenge_participations')


