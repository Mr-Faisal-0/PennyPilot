"""DSA benchmark, structure inspection, and ML model metrics endpoints."""

from __future__ import annotations

from flask import Blueprint, current_app, g, jsonify, request

from pennypilot.dsa import run_dsa_benchmark
from pennypilot.ml import SmartCategorizer
from pennypilot.services.auth_service import require_auth
from pennypilot.services.finance_service import FinanceService

dsa_bp = Blueprint("dsa", __name__, url_prefix="/api")


@dsa_bp.get("/dsa/benchmark")
@require_auth
def benchmark_dsa() -> tuple:
    finance: FinanceService = current_app.extensions["finance_service"]
    sizes_param = request.args.get("sizes", "")
    sizes: list[int] | None = None
    if sizes_param:
        parsed = []
        for s in sizes_param.split(","):
            s = s.strip()
            if s.isdigit():
                parsed.append(min(25000, max(10, int(s))))
        if parsed:
            sizes = parsed

    user_txns = finance._fetch_user_transactions_array(g.current_user["id"]).to_list()
    report = run_dsa_benchmark(sizes=sizes, user_transactions=user_txns)
    return jsonify(report), 200


@dsa_bp.get("/dsa/structures")
@require_auth
def dsa_structures() -> tuple:
    finance: FinanceService = current_app.extensions["finance_service"]
    return jsonify(finance.get_dsa_structures_state(g.current_user["id"])), 200


@dsa_bp.get("/ml/metrics")
def ml_metrics() -> tuple:
    categorizer: SmartCategorizer = current_app.extensions["categorizer"]
    return jsonify(
        {
            "classes": categorizer.classes,
            "vocab_size": len(categorizer.vocab),
            "metrics": categorizer.metrics,
        }
    ), 200
