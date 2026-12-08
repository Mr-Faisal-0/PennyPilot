"""API tests for budgets, FIFO NotificationQueue alerts, analytics, and DSA Lab."""

from __future__ import annotations


def test_budgets_alerts_analytics_and_dsa_endpoints(client, auth_headers):
    # Set Food budget for 2026-12 at ₹1,000 with 80% threshold
    b_res = client.post(
        "/api/budgets",
        headers=auth_headers,
        json={
            "category": "Food",
            "month": "2026-12",
            "monthly_limit": 1000.0,
            "alert_threshold": 80.0,
        },
    )
    assert b_res.status_code == 201

    # Add ₹850 Food expense -> triggers WARNING notification via FIFO Queue
    t1 = client.post(
        "/api/transactions",
        headers=auth_headers,
        json={
            "title": "BigBasket Groceries",
            "type": "expense",
            "amount": 850.0,
            "txn_date": "2026-12-05",
            "category": "Food",
        },
    )
    assert t1.status_code == 201
    alerts_1 = t1.get_json()["alerts"]
    assert len(alerts_1) == 1
    assert alerts_1[0]["level"] == "warning"

    # Add ₹300 Food expense -> pushes spent to ₹1,150 -> CRITICAL exceeded alert
    t2 = client.post(
        "/api/transactions",
        headers=auth_headers,
        json={
            "title": "Zomato Dinner",
            "type": "expense",
            "amount": 300.0,
            "txn_date": "2026-12-06",
            "category": "Food",
        },
    )
    assert t2.status_code == 201
    assert t2.get_json()["alerts"][0]["level"] == "critical"

    # Check budgets status
    b_list = client.get("/api/budgets?month=2026-12", headers=auth_headers).get_json()["budgets"]
    assert len(b_list) == 1
    assert b_list[0]["spent"] == 1150.0
    assert b_list[0]["status"] == "exceeded"

    # Check notifications & mark read
    n_res = client.get("/api/notifications", headers=auth_headers).get_json()
    assert n_res["unread_count"] == 2
    assert n_res["queue_stats"]["total_dequeued"] >= 2
    assert client.post("/api/notifications/read-all", headers=auth_headers).status_code == 200
    assert client.get("/api/notifications", headers=auth_headers).get_json()["unread_count"] == 0

    # Analytics monthly & categories
    m_res = client.get("/api/analytics/monthly", headers=auth_headers).get_json()
    assert m_res["totals"]["expenses"] == 1150.0

    c_res = client.get("/api/analytics/categories?month=2026-12", headers=auth_headers).get_json()
    assert c_res["top_spending_categories"][0]["category"] == "Food"
    assert c_res["highest_expenses"][0]["amount"] == 850.0

    # DSA & ML Lab endpoints
    assert client.get("/api/dsa/structures", headers=auth_headers).status_code == 200
    bench = client.get("/api/dsa/benchmark?sizes=50,150", headers=auth_headers).get_json()
    assert len(bench["scaling_results"]) == 2
    assert client.get("/api/ml/metrics").status_code == 200
