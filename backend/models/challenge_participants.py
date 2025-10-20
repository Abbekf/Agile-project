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

    status = db.Column(db.String(20), nullable=False, default="active")  # "active" | "completed" | "left"
    joined_at = db.Column(db.DateTime(timezone=True),
                          default=lambda: datetime.now(timezone.utc))
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)

    # ✅ Matchar ovanstående back_populates
    challenge = db.relationship('Challenge', back_populates='participants')
    user = db.relationship('User', backref='challenge_participations')
