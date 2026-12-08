"""Authentication endpoints (/api/auth/*)."""

from __future__ import annotations

from flask import Blueprint, current_app, g, jsonify, request

from pennypilot.services.auth_service import AuthError, AuthService, require_auth

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register() -> tuple:
    payload = request.get_json(silent=True) or {}
    auth_service: AuthService = current_app.extensions["auth_service"]
    try:
        result = auth_service.register(
            name=payload.get("name", ""),
            email=payload.get("email", ""),
            password=payload.get("password", ""),
        )
        return jsonify(result), 201
    except AuthError as exc:
        return jsonify({"error": exc.message}), exc.status_code


@auth_bp.post("/login")
def login() -> tuple:
    payload = request.get_json(silent=True) or {}
    auth_service: AuthService = current_app.extensions["auth_service"]
    try:
        result = auth_service.login(
            email=payload.get("email", ""),
            password=payload.get("password", ""),
        )
        return jsonify(result), 200
    except AuthError as exc:
        return jsonify({"error": exc.message}), exc.status_code


@auth_bp.get("/me")
@require_auth
def me() -> tuple:
    return jsonify({"user": g.current_user}), 200
