"""Spending analytics endpoints (/api/analytics/*)."""

from __future__ import annotations

from flask import Blueprint, current_app, g, jsonify, request

from pennypilot.services.auth_service import require_auth
from pennypilot.services.finance_service import FinanceService, ValidationError

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


def _finance() -> FinanceService:
    return current_app.extensions["finance_service"]


@analytics_bp.get("/monthly")
@require_auth
def monthly_analytics() -> tuple:
    year = request.args.get("year")
    data = _finance().get_monthly_analytics(g.current_user["id"], year=year)
    return jsonify(data), 200


@analytics_bp.get("/categories")
@require_auth
def category_analytics() -> tuple:
    month = request.args.get("month")
    txn_type = request.args.get("type", "expense")
    top_k = int(request.args.get("top_k", "5"))
    try:
        data = _finance().get_category_analytics(
            g.current_user["id"],
            month=month if month else None,
            txn_type=txn_type,
            top_k=max(1, top_k),
        )
        return jsonify(data), 200
    except ValidationError as exc:
        return jsonify({"error": exc.message}), exc.status_code
