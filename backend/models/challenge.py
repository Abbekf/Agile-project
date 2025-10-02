from backend.config.db import db
from datetime import datetime, timezone

class Challenge(db.Model):
    __tablename__ = 'challenge'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    start_date = db.Column(db.DateTime, nullable=False)
    duration = db.Column(db.Integer, nullable=True)
    span = db.Column(db.Integer, nullable=True)
    todo = db.Column(db.String(1000), nullable=True)
    host_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)

    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    user = db.relationship('User', back_populates='challenge')

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'start_date': self.start_date.strftime('%Y-%m-%d %H:%M') if self.start_date else None,
            'duration': self.duration,
            'span': self.span,
            'todo': self.todo,
            'host_id': self.host_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def to_light_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'start_date': self.start_date.strftime('%Y-%m-%d %H:%M') if self.start_date else None,
            'duration': self.duration,
            'host_id': self.host_id,
        }

    def __repr__(self):
        return f"<Challenge {self.title}>"

