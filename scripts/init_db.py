"""Initialize PennyPilot database schema and optionally seed a demo account."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from config import Config
from pennypilot.db import DatabaseManager
from pennypilot.ml import SmartCategorizer
from pennypilot.services.auth_service import AuthError, AuthService
from pennypilot.services.finance_service import FinanceService


def seed_demo_user(db: DatabaseManager, full_1000: bool = False) -> None:
    auth = AuthService(db=db, secret_key=Config.SECRET_KEY)
    model_path = Path(Config.MODEL_PATH)
    categorizer = SmartCategorizer.load(model_path) if model_path.exists() else SmartCategorizer()
    finance = FinanceService(db=db, categorizer=categorizer)

    demo_email = "demo@pennypilot.in"
    try:
        res = auth.register("Aarav Sharma", demo_email, "Demo@1234")
        user_id = res["user"]["id"]
        print(f"Created demo user: {demo_email} / Demo@1234")
    except AuthError:
        user_row = db.fetch_one("SELECT id FROM users WHERE email = %s", (demo_email,))
        assert user_row is not None
        user_id = user_row["id"]
        print(f"Demo user already exists: {demo_email}")

    existing_txns = db.fetch_one(
        "SELECT COUNT(*) AS cnt FROM transactions WHERE user_id = %s", (user_id,)
    )
    if existing_txns and int(existing_txns["cnt"]) == 0:
        if full_1000 and Path(Config.SAMPLE_DATASET_PATH).exists():
            records = json.loads(Path(Config.SAMPLE_DATASET_PATH).read_text(encoding="utf-8"))
            inserted = finance.seed_transactions(user_id, records)
            print(f"Seeded {inserted} sample transactions for demo user.")
        else:
            today = date.today()
            starter = [
                {"title": "Monthly Software Engineer Salary", "type": "income", "amount": 85000.0, "txn_date": (today - timedelta(days=18)).isoformat(), "category": "Salary", "payment_method": "NEFT"},
                {"title": "Freelance Python API Project", "type": "income", "amount": 18500.0, "txn_date": (today - timedelta(days=9)).isoformat(), "category": "Freelance & Stipend", "payment_method": "UPI"},
                {"title": "2BHK Apartment Rent", "type": "expense", "amount": 18500.0, "txn_date": (today - timedelta(days=17)).isoformat(), "category": "Housing & Rent", "payment_method": "NetBanking"},
                {"title": "DMart Monthly Groceries", "type": "expense", "amount": 4250.0, "txn_date": (today - timedelta(days=12)).isoformat(), "category": "Food", "payment_method": "UPI"},
                {"title": "Swiggy Biryani Dinner", "type": "expense", "amount": 480.0, "txn_date": (today - timedelta(days=6)).isoformat(), "category": "Food", "payment_method": "UPI"},
                {"title": "Namma Metro Card Recharge", "type": "expense", "amount": 1000.0, "txn_date": (today - timedelta(days=11)).isoformat(), "category": "Travel", "payment_method": "UPI"},
                {"title": "BESCOM Electricity Bill", "type": "expense", "amount": 1840.0, "txn_date": (today - timedelta(days=8)).isoformat(), "category": "Utilities & Bills", "payment_method": "UPI"},
                {"title": "Algorithms & DSA Reference Book", "type": "expense", "amount": 1299.0, "txn_date": (today - timedelta(days=5)).isoformat(), "category": "Education", "payment_method": "Debit Card"},
                {"title": "Amazon Wireless Mouse", "type": "expense", "amount": 1499.0, "txn_date": (today - timedelta(days=4)).isoformat(), "category": "Shopping", "payment_method": "Credit Card"},
                {"title": "BookMyShow IMAX Tickets", "type": "expense", "amount": 780.0, "txn_date": (today - timedelta(days=3)).isoformat(), "category": "Entertainment", "payment_method": "UPI"},
                {"title": "Apollo Pharmacy Vitamins", "type": "expense", "amount": 640.0, "txn_date": (today - timedelta(days=2)).isoformat(), "category": "Health & Wellness", "payment_method": "UPI"},
            ]
            for item in starter:
                finance.create_transaction(user_id, item)
            print(f"Seeded {len(starter)} starter transactions for demo user.")

        month_str = today.isoformat()[:7]
        finance.upsert_budget(user_id, {"category": "Food", "month": month_str, "monthly_limit": 5500.0, "alert_threshold": 80})
        finance.upsert_budget(user_id, {"category": "Shopping", "month": month_str, "monthly_limit": 3000.0, "alert_threshold": 80})
        finance.upsert_budget(user_id, {"category": "Travel", "month": month_str, "monthly_limit": 2500.0, "alert_threshold": 80})
        print(f"Configured starter monthly budgets for {month_str}.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize PennyPilot database")
    parser.add_argument("--seed-demo", action="store_true", help="Create demo account with starter data")
    parser.add_argument("--seed-1000", action="store_true", help="Seed full 1,000 transactions for demo account")
    args = parser.parse_args()

    db = DatabaseManager(Config)
    try:
        db.init_schema()
        print(f"Schema initialized successfully using backend: {db.backend}")
        if args.seed_demo or args.seed_1000:
            seed_demo_user(db, full_1000=args.seed_1000)
    except Exception as exc:
        print(f"Database initialization failed ({db.backend}): {exc}", file=sys.stderr)
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
