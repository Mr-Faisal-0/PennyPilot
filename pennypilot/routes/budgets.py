"""Budget management endpoints (/api/budgets/*)."""

from __future__ import annotations

from flask import Blueprint, current_app, g, jsonify, request

from pennypilot.services.auth_service import require_auth
from pennypilot.services.finance_service import FinanceService, ValidationError

budgets_bp = Blueprint("budgets", __name__, url_prefix="/api/budgets")


def _finance() -> FinanceService:
    return current_app.extensions["finance_service"]


@budgets_bp.get("")
@require_auth
def get_budgets() -> tuple:
    month = request.args.get("month")
    try:
        data = _finance().list_budgets(g.current_user["id"], month=month if month else None)
        return jsonify(data), 200
    except ValidationError as exc:
        return jsonify({"error": exc.message}), exc.status_code


@budgets_bp.post("")
@require_auth
def create_or_update_budget() -> tuple:
    payload = request.get_json(silent=True) or {}
    try:
        data = _finance().upsert_budget(g.current_user["id"], payload)
        return jsonify(data), 201
    except ValidationError as exc:
        return jsonify({"error": exc.message}), exc.status_code


@budgets_bp.delete("/<int:budget_id>")
@require_auth
def delete_budget(budget_id: int) -> tuple:
    deleted = _finance().delete_budget(g.current_user["id"], budget_id)
    if not deleted:
        return jsonify({"error": "Budget not found."}), 404
    return jsonify({"deleted": True}), 200
