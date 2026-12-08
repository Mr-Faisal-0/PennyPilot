"""Transaction management, search, sorting, undo, auto-categorize, and CSV export."""

from __future__ import annotations

import json
from pathlib import Path

from flask import Blueprint, Response, current_app, g, jsonify, request

from pennypilot.ml import SmartCategorizer
from pennypilot.services.auth_service import require_auth
from pennypilot.services.export_service import export_transactions_csv
from pennypilot.services.finance_service import FinanceService, ValidationError

transactions_bp = Blueprint("transactions", __name__, url_prefix="/api")


def _finance() -> FinanceService:
    return current_app.extensions["finance_service"]


@transactions_bp.get("/categories")
def get_categories() -> tuple:
    return jsonify({"categories": _finance().list_categories()}), 200


@transactions_bp.get("/transactions")
@require_auth
def get_transactions() -> tuple:
    try:
        data = _finance().list_transactions(
            user_id=g.current_user["id"],
            search=request.args.get("search", ""),
            category=request.args.get("category", ""),
            txn_type=request.args.get("type", ""),
            start_date=request.args.get("start_date", ""),
            end_date=request.args.get("end_date", ""),
            sort_by=request.args.get("sort_by", "date"),
            sort_order=request.args.get("sort_order", "desc"),
        )
        return jsonify(data), 200
    except ValidationError as exc:
        return jsonify({"error": exc.message}), exc.status_code


@transactions_bp.post("/transactions")
@require_auth
def create_transaction() -> tuple:
    payload = request.get_json(silent=True) or {}
    try:
        result = _finance().create_transaction(g.current_user["id"], payload)
        return jsonify(result), 201
    except ValidationError as exc:
        return jsonify({"error": exc.message}), exc.status_code


@transactions_bp.put("/transactions/<int:txn_id>")
@require_auth
def update_transaction(txn_id: int) -> tuple:
    payload = request.get_json(silent=True) or {}
    try:
        result = _finance().update_transaction(g.current_user["id"], txn_id, payload)
        return jsonify(result), 200
    except ValidationError as exc:
        return jsonify({"error": exc.message}), exc.status_code


@transactions_bp.delete("/transactions/<int:txn_id>")
@require_auth
def delete_transaction(txn_id: int) -> tuple:
    try:
        result = _finance().delete_transaction(g.current_user["id"], txn_id)
        return jsonify(result), 200
    except ValidationError as exc:
        return jsonify({"error": exc.message}), exc.status_code


@transactions_bp.post("/transactions/undo")
@require_auth
def undo_transaction() -> tuple:
    try:
        result = _finance().undo_last_action(g.current_user["id"])
        return jsonify(result), 200
    except ValidationError as exc:
        return jsonify({"error": exc.message}), exc.status_code


@transactions_bp.get("/transactions/export")
@require_auth
def export_transactions() -> Response | tuple:
    try:
        data = _finance().list_transactions(
            user_id=g.current_user["id"],
            search=request.args.get("search", ""),
            category=request.args.get("category", ""),
            txn_type=request.args.get("type", ""),
            start_date=request.args.get("start_date", ""),
            end_date=request.args.get("end_date", ""),
            sort_by=request.args.get("sort_by", "date"),
            sort_order=request.args.get("sort_order", "desc"),
        )
        csv_text = export_transactions_csv(data["transactions"])
        return Response(
            csv_text,
            status=200,
            mimetype="text/csv",
            headers={
                "Content-Disposition": "attachment; filename=pennypilot_transactions.csv"
            },
        )
    except ValidationError as exc:
        return jsonify({"error": exc.message}), exc.status_code


@transactions_bp.post("/transactions/suggest-category")
def suggest_category() -> tuple:
    payload = request.get_json(silent=True) or {}
    title = str(payload.get("title", "")).strip()
    categorizer: SmartCategorizer = current_app.extensions["categorizer"]
    prediction = categorizer.predict(title)
    return jsonify(prediction), 200


@transactions_bp.post("/transactions/seed-benchmark")
@require_auth
def seed_benchmark_dataset() -> tuple:
    payload = request.get_json(silent=True) or {}
    count = min(1000, max(10, int(payload.get("count", 1000))))
    sample_path = Path(current_app.config["SAMPLE_DATASET_PATH"])
    if sample_path.exists():
        records = json.loads(sample_path.read_text(encoding="utf-8"))[:count]
    else:
        from pennypilot.dsa.benchmark import generate_synthetic_transactions

        records = generate_synthetic_transactions(count=count, seed=42)

    inserted = _finance().seed_transactions(g.current_user["id"], records)
    return jsonify({"inserted": inserted, "message": f"Seeded {inserted} sample transactions."}), 201
