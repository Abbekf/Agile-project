from flask import Blueprint
from backend.controllers.user_controller import get_my_stats

user_bp = Blueprint("user_bp", __name__, url_prefix="/api/users")
user_bp.add_url_rule("/me/stats", view_func=get_my_stats, methods=["GET"])
