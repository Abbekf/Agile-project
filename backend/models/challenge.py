# backend/models/challenge.py
from backend.config.db import db
from datetime import datetime, timezone
import secrets

class Challenge(db.Model):
    __tablename__ = "challenges"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)

    # When the challenge starts and when it must be completed
    start_at = db.Column(db.DateTime(timezone=True), nullable=False,
                        default=lambda: datetime.now(timezone.utc))
    deadline_at = db.Column(db.DateTime(timezone=True), nullable=True)

    # Who created/hosts this challenge
    host_id = db.Column(db.Integer, db.ForeignKey('users.id'),
                        nullable=False, index=True)

    # Score is unknown until completion (RNG 1–50); keep it NULL until then
    score = db.Column(db.Integer, nullable=True)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)

    created_at = db.Column(db.DateTime(timezone=True),
                        default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True),
                        default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc))

    invites = db.relationship('ChallengeInvite', backref='challenge',
                            lazy=True, cascade='all, delete-orphan')



class ChallengeInvite(db.Model):
    __tablename__ = "challenge_invites"

    id = db.Column(db.Integer, primary_key=True)
    challenge_id = db.Column(db.Integer, db.ForeignKey('challenges.id'),
                            nullable=False, index=True)
    inviter_id = db.Column(db.Integer, db.ForeignKey('users.id'),
                        nullable=False)

    invitee_email = db.Column(db.String(255), nullable=False)
    invitee_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # 👈 ny rad

    token = db.Column(db.String(64), nullable=False, unique=True, index=True)
    status = db.Column(db.String(20), nullable=False, default="pending")
    created_at = db.Column(db.DateTime(timezone=True),
                           default=lambda: datetime.now(timezone.utc))
    expires_at = db.Column(db.DateTime(timezone=True), nullable=True)

    inviter = db.relationship("User", foreign_keys=[inviter_id])
    invitee = db.relationship("User", foreign_keys=[invitee_id])

    @staticmethod
    def new_token():
        return secrets.token_urlsafe(16)
