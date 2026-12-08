"""Budget alert notification endpoints (/api/notifications/*)."""

from __future__ import annotations

from flask import Blueprint, current_app, g, jsonify

from pennypilot.services.auth_service import require_auth
from pennypilot.services.finance_service import FinanceService

notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


def _finance() -> FinanceService:
    return current_app.extensions["finance_service"]


@notifications_bp.get("")
@require_auth
def get_notifications() -> tuple:
    return jsonify(_finance().list_notifications(g.current_user["id"])), 200


@notifications_bp.post("/<int:notif_id>/read")
@require_auth
def mark_read(notif_id: int) -> tuple:
    updated = _finance().mark_notification_read(g.current_user["id"], notif_id)
    if not updated:
        return jsonify({"error": "Notification not found."}), 404
    return jsonify({"updated": True}), 200


@notifications_bp.post("/read-all")
@require_auth
def mark_all_read() -> tuple:
    count = _finance().mark_all_notifications_read(g.current_user["id"])
    return jsonify({"updated_count": count}), 200
