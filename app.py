"""PennyPilot Flask application factory and server entrypoint."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, send_from_directory

from config import Config
from pennypilot.db import DatabaseManager
from pennypilot.ml import SmartCategorizer
from pennypilot.routes import ALL_BLUEPRINTS
from pennypilot.services.auth_service import AuthService
from pennypilot.services.finance_service import FinanceService


def _load_or_train_categorizer(app: Flask) -> SmartCategorizer:
    model_path = Path(app.config["MODEL_PATH"])
    if model_path.exists():
        return SmartCategorizer.load(model_path)

    train_path = Path(app.config["TRAINING_DATASET_PATH"])
    categorizer = SmartCategorizer(alpha=0.5)
    if train_path.exists():
        samples = json.loads(train_path.read_text(encoding="utf-8"))
        categorizer.metrics = categorizer.evaluate(samples, test_ratio=0.25, seed=42)
        categorizer.fit(samples)
        categorizer.save(model_path)
    return categorizer


def create_app(config_object: type[Any] | Any = Config, init_db: bool = True) -> Flask:
    """Create and configure the PennyPilot Flask application."""
    static_dir = Path(__file__).resolve().parent / "static"
    app = Flask(__name__, static_folder=str(static_dir), static_url_path="")
    app.config.from_object(config_object)

    db = DatabaseManager(app.config)
    # Allow dict-like access on app.config inside DatabaseManager via attribute fallback
    if isinstance(app.config, dict):
        class _CfgView:
            def __getattr__(self, item: str) -> Any:
                return app.config.get(item)

        db = DatabaseManager(_CfgView())

    if init_db:
        db.init_schema()

    categorizer = _load_or_train_categorizer(app)
    auth_service = AuthService(
        db=db,
        secret_key=app.config["SECRET_KEY"],
        token_ttl=int(app.config.get("TOKEN_EXPIRY_SECONDS", 86400)),
    )
    finance_service = FinanceService(db=db, categorizer=categorizer)

    app.extensions["db"] = db
    app.extensions["categorizer"] = categorizer
    app.extensions["auth_service"] = auth_service
    app.extensions["finance_service"] = finance_service

    for bp in ALL_BLUEPRINTS:
        app.register_blueprint(bp)

    @app.get("/api/health")
    def health() -> tuple:
        return (
            jsonify(
                {
                    "status": "ok",
                    "app": "PennyPilot",
                    "tagline": "Take Control of Every Rupee.",
                    "db_backend": db.backend,
                }
            ),
            200,
        )

    @app.get("/")
    def index() -> Any:
        return send_from_directory(str(static_dir), "index.html")

    return app


if __name__ == "__main__":
    flask_app = create_app(Config, init_db=True)
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    flask_app.run(host="127.0.0.1", port=port, debug=debug)
