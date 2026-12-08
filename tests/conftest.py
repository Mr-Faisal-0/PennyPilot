"""Shared pytest fixtures for PennyPilot."""

from __future__ import annotations

import pytest

from app import create_app
from config import TestConfig


@pytest.fixture()
def app():
    application = create_app(TestConfig, init_db=True)
    yield application
    db = application.extensions.get("db")
    if db is not None:
        db.close()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def auth_headers(client):
    res = client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": "testuser@pennypilot.in",
            "password": "Password123",
        },
    )
    assert res.status_code == 201
    token = res.get_json()["token"]
    return {"Authorization": f"Bearer {token}"}
