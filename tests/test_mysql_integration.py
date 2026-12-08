"""Optional real MySQL integration test suite (enabled via RUN_MYSQL_TESTS=1)."""

from __future__ import annotations

import os
import pytest

from config import Config
from pennypilot.db import DatabaseManager
from pennypilot.ml import SmartCategorizer
from pennypilot.services.auth_service import AuthService
from pennypilot.services.finance_service import FinanceService


@pytest.mark.skipif(
    os.environ.get("RUN_MYSQL_TESTS") != "1",
    reason="Set RUN_MYSQL_TESTS=1 with a running MySQL server to verify MySQL DDL & CRUD.",
)
def test_mysql_end_to_end():
    class MySQLTestCfg(Config):
        DB_BACKEND = "mysql"
        MYSQL_DATABASE = os.environ.get("MYSQL_TEST_DATABASE", "pennypilot_test")

    db = DatabaseManager(MySQLTestCfg)
    db.init_schema()
    try:
        auth = AuthService(db, secret_key="mysql-test-secret")
        reg = auth.register("MySQL Tester", "mysql_tester@pennypilot.in", "TestPass123")
        user_id = reg["user"]["id"]

        finance = FinanceService(db, SmartCategorizer())
        finance.upsert_budget(
            user_id,
            {"category": "Food", "month": "2026-12", "monthly_limit": 200.0, "alert_threshold": 80.0},
        )
        created = finance.create_transaction(
            user_id,
            {
                "title": "MySQL Verified Coffee",
                "type": "expense",
                "amount": 180.50,
                "txn_date": "2026-12-08",
                "category": "Food",
            },
        )
        assert created["transaction"]["amount"] == 180.50
        assert len(created["alerts"]) == 1
        assert created["alerts"][0]["level"] == "warning"

        notif_id = created["alerts"][0]["id"]
        assert finance.mark_notification_read(user_id, notif_id) is True
        # Idempotent re-mark should still return True via CLIENT.FOUND_ROWS
        assert finance.mark_notification_read(user_id, notif_id) is True

        res = finance.list_transactions(user_id)
        assert res["summary"]["total_expenses"] == 180.50

        monthly = finance.get_monthly_analytics(user_id)
        assert monthly["totals"]["expenses"] == 180.50

        cats = finance.get_category_analytics(user_id, month="2026-12")
        assert cats["top_spending_categories"][0]["category"] == "Food"
    finally:
        with db.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f"DROP DATABASE IF EXISTS `{MySQLTestCfg.MYSQL_DATABASE}`")
        db.close()
