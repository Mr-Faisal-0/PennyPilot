"""Authentication, password hashing, and bearer token utilities."""

from __future__ import annotations

import functools
import re
from typing import Any, Callable

from flask import current_app, g, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from pennypilot.db import DatabaseManager

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class AuthError(Exception):
    """Domain error raised on authentication or validation failures."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class AuthService:
    """Handles user registration, credential verification, and signed API tokens."""

    def __init__(self, db: DatabaseManager, secret_key: str, token_ttl: int = 86400) -> None:
        self.db = db
        self.serializer = URLSafeTimedSerializer(secret_key, salt="pennypilot-auth")
        self.token_ttl = token_ttl

    def issue_token(self, user: dict[str, Any]) -> str:
        return self.serializer.dumps({"user_id": user["id"], "email": user["email"]})

    def verify_token(self, token: str) -> dict[str, Any] | None:
        try:
            payload = self.serializer.loads(token, max_age=self.token_ttl)
        except (BadSignature, SignatureExpired):
            return None
        user = self.db.fetch_one(
            "SELECT id, name, email, created_at FROM users WHERE id = %s",
            (payload["user_id"],),
        )
        return user

    def register(self, name: str, email: str, password: str) -> dict[str, Any]:
        clean_name = (name or "").strip()
        clean_email = (email or "").strip().lower()
        raw_password = password or ""

        if len(clean_name) < 2:
            raise AuthError("Name must be at least 2 characters.", 400)
        if not EMAIL_REGEX.match(clean_email):
            raise AuthError("Please enter a valid email address.", 400)
        if len(raw_password) < 6:
            raise AuthError("Password must be at least 6 characters long.", 400)

        existing = self.db.fetch_one("SELECT id FROM users WHERE email = %s", (clean_email,))
        if existing is not None:
            raise AuthError("An account with this email already exists.", 409)

        pw_hash = generate_password_hash(raw_password, method="pbkdf2:sha256")
        user_id = self.db.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
            (clean_name, clean_email, pw_hash),
        )
        user = self.db.fetch_one(
            "SELECT id, name, email, created_at FROM users WHERE id = %s",
            (user_id,),
        )
        assert user is not None
        token = self.issue_token(user)
        return {"user": user, "token": token}

    def login(self, email: str, password: str) -> dict[str, Any]:
        clean_email = (email or "").strip().lower()
        raw_password = password or ""
        if not clean_email or not raw_password:
            raise AuthError("Email and password are required.", 400)

        user_row = self.db.fetch_one(
            "SELECT id, name, email, password_hash, created_at FROM users WHERE email = %s",
            (clean_email,),
        )
        if user_row is None or not check_password_hash(user_row["password_hash"], raw_password):
            raise AuthError("Invalid email or password.", 401)

        public_user = {
            "id": user_row["id"],
            "name": user_row["name"],
            "email": user_row["email"],
            "created_at": user_row["created_at"],
        }
        token = self.issue_token(public_user)
        return {"user": public_user, "token": token}


def require_auth(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Flask route decorator enforcing Bearer token authentication."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        auth_header = request.headers.get("Authorization", "")
        token = ""
        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()
        elif request.args.get("token"):
            token = request.args.get("token", "").strip()

        if not token:
            return jsonify({"error": "Authentication token required."}), 401

        auth_service: AuthService = current_app.extensions["auth_service"]
        user = auth_service.verify_token(token)
        if user is None:
            return jsonify({"error": "Invalid or expired authentication token."}), 401

        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper
