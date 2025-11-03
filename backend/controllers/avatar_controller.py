# backend/controllers/avatar_controller.py
from backend.models.avatar import Avatar
from backend.config.db import db

def create_avatar(data):
    """Skapa en ny avatar"""
    avatar = Avatar(**data)
    db.session.add(avatar)
    db.session.commit()
    return avatar.to_dict()

def get_avatar_by_user(user_id):
    """Hämta avatar kopplad till en användare"""
    avatar = Avatar.query.filter_by(user_id=user_id).first()
    if not avatar:
        return None
    return avatar.to_dict()

def update_avatar(user_id, data):
    """Uppdatera en användares avatar"""
    avatar = Avatar.query.filter_by(user_id=user_id).first()
    if not avatar:
        return None
    for key, value in data.items():
        if hasattr(avatar, key):
            setattr(avatar, key, value)
    db.session.commit()
    return avatar.to_dict()