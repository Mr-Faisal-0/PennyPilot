"""API authentication tests (/api/auth/*)."""

from __future__ import annotations


def test_register_login_and_me(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Faisal Pasha",
            "email": "faisal@pennypilot.in",
            "password": "StrongPassword99",
        },
    )
    assert reg.status_code == 201
    reg_body = reg.get_json()
    assert reg_body["user"]["email"] == "faisal@pennypilot.in"
    assert "token" in reg_body

    # Duplicate email returns 409
    dup = client.post(
        "/api/auth/register",
        json={
            "name": "Faisal Duplicate",
            "email": "faisal@pennypilot.in",
            "password": "StrongPassword99",
        },
    )
    assert dup.status_code == 409

    # Wrong password returns 401
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "faisal@pennypilot.in", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    # Valid login returns fresh token
    ok_login = client.post(
        "/api/auth/login",
        json={"email": "faisal@pennypilot.in", "password": "StrongPassword99"},
    )
    assert ok_login.status_code == 200
    token = ok_login.get_json()["token"]

    # Protected /me works with Bearer token and rejects unauthenticated requests
    assert client.get("/api/auth/me").status_code == 401
    me_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.get_json()["user"]["name"] == "Faisal Pasha"
