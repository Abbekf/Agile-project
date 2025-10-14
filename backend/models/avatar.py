from backend.config.db import db

class Avatar(db.Model):
    __tablename__ = 'avatars'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # Avataar attribut (exempel)
    top_type = db.Column(db.String(100), default='ShortHairShortFlat')
    accessories_type = db.Column(db.String(100), default='Blank')
    hair_color = db.Column(db.String(50), default='BrownDark')
    facial_hair_type = db.Column(db.String(100), default='Blank')
    clothe_type = db.Column(db.String(100), default='Hoodie')
    clothe_color = db.Column(db.String(50), default='Gray02')
    eye_type = db.Column(db.String(100), default='Default')
    eyebrow_type = db.Column(db.String(100), default='Default')
    mouth_type = db.Column(db.String(100), default='Smile')
    skin_color = db.Column(db.String(50), default='Light')

    # Relation till användaren
    user = db.relationship('User', backref=db.backref('avatar', uselist=False))

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'top_type': self.top_type,
            'accessories_type': self.accessories_type,
            'hair_color': self.hair_color,
            'facial_hair_type': self.facial_hair_type,
            'clothe_type': self.clothe_type,
            'clothe_color': self.clothe_color,
            'eye_type': self.eye_type,
            'eyebrow_type': self.eyebrow_type,
            'mouth_type': self.mouth_type,
            'skin_color': self.skin_color,
        }

    def __repr__(self):
        return f"<Avatar user_id={self.user_id}>"
