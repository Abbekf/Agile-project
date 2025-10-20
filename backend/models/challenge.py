# backend/models/challenge.py
from backend.config.db import db
from datetime import datetime, timezone


class Challenge(db.Model):
    __tablename__ = "challenges"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    start_at = db.Column(db.DateTime(timezone=True), nullable=False,
                         default=lambda: datetime.now(timezone.utc))
    deadline_at = db.Column(db.DateTime(timezone=True))
    host_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    score = db.Column(db.Integer)
    completed_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True),
                           default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True),
                           default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    host = db.relationship('User', backref='hosted_challenges')

    # ✅ Korrekt relation
    participants = db.relationship(
        'ChallengeParticipant',
        back_populates='challenge',
        cascade='all, delete-orphan'
    )
