"""API tests for transactions CRUD, search, Merge Sort, Undo Stack, and CSV export."""

from __future__ import annotations


def test_transactions_crud_sort_search_undo_and_csv(client, auth_headers):
    # Create income + 2 expenses
    inc = client.post(
        "/api/transactions",
        headers=auth_headers,
        json={
            "title": "Monthly Internship Stipend",
            "type": "income",
            "amount": 25000.00,
            "txn_date": "2026-12-01",
            "category": "Freelance & Stipend",
        },
    )
    assert inc.status_code == 201

    exp1 = client.post(
        "/api/transactions",
        headers=auth_headers,
        json={
            "title": "Swiggy Masala Dosa",
            "type": "expense",
            "amount": 240.00,
            "txn_date": "2026-12-02",
            "category": "Food",
        },
    )
    assert exp1.status_code == 201
    exp1_id = exp1.get_json()["transaction"]["id"]

    # Omit category to exercise ML auto-categorization fallback on backend
    exp2 = client.post(
        "/api/transactions",
        headers=auth_headers,
        json={
            "title": "=SUM(A1:A2) Uber metro ride",
            "type": "expense",
            "amount": 850.00,
            "txn_date": "2026-12-03",
        },
    )
    assert exp2.status_code == 201
    exp2_txn = exp2.get_json()["transaction"]
    assert exp2_txn["category_name"] == "Travel"

    # List & verify summary math (25000 - 1090 = 23910)
    list_res = client.get("/api/transactions?sort_by=amount&sort_order=desc", headers=auth_headers)
    assert list_res.status_code == 200
    body = list_res.get_json()
    assert body["summary"]["total_income"] == 25000.0
    assert body["summary"]["total_expenses"] == 1090.0
    assert body["summary"]["balance"] == 23910.0
    assert [t["amount"] for t in body["transactions"]] == [25000.0, 850.0, 240.0]

    # Binary search by exact amount
    search_amt = client.get("/api/transactions?search=240", headers=auth_headers)
    assert search_amt.status_code == 200
    assert len(search_amt.get_json()["transactions"]) == 1
    assert search_amt.get_json()["dsa_telemetry"]["search"]["mode"] == "binary_amount"

    # Update transaction
    upd = client.put(
        f"/api/transactions/{exp1_id}",
        headers=auth_headers,
        json={"title": "Swiggy Masala Dosa Combo", "amount": 320.0},
    )
    assert upd.status_code == 200
    assert upd.get_json()["transaction"]["amount"] == 320.0

    # Undo UPDATE via Stack
    undo_upd = client.post("/api/transactions/undo", headers=auth_headers)
    assert undo_upd.status_code == 200
    assert undo_upd.get_json()["undone_action"] == "UPDATE"
    assert undo_upd.get_json()["transaction"]["amount"] == 240.0

    # Delete and Undo DELETE via Stack
    del_res = client.delete(f"/api/transactions/{exp1_id}", headers=auth_headers)
    assert del_res.status_code == 200
    undo_del = client.post("/api/transactions/undo", headers=auth_headers)
    assert undo_del.status_code == 200
    assert undo_del.get_json()["undone_action"] == "DELETE"

    # CSV export neutralizes leading '=' formula payload
    csv_res = client.get("/api/transactions/export", headers=auth_headers)
    assert csv_res.status_code == 200
    csv_text = csv_res.data.decode("utf-8")
    assert "'=SUM(A1:A2) Uber metro ride" in csv_text
    assert "Swiggy Masala Dosa" in csv_text

    # Suggest category endpoint
    sug = client.post("/api/transactions/suggest-category", json={"title": "BESCOM electricity bill"})
    assert sug.status_code == 200
    assert sug.get_json()["category"] == "Utilities & Bills"
