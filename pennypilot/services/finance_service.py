"""Core personal finance service integrating MySQL/SQLite persistence with DSA."""

from __future__ import annotations

import threading
from datetime import date, datetime
from typing import Any

from pennypilot.db import DatabaseManager
from pennypilot.dsa import (
    HashMap,
    NotificationQueue,
    QueuedNotification,
    TransactionArray,
    UndoAction,
    UndoStack,
    group_transactions_by_category,
    merge_sort,
    smart_search_transactions,
    top_k_expenses,
    top_k_spending_categories,
)
from pennypilot.ml import SmartCategorizer


class ValidationError(Exception):
    """Domain validation error mapped to HTTP 4xx status codes."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _validate_iso_date(value: str) -> str:
    raw = (value or "").strip()
    try:
        parsed = datetime.strptime(raw, "%Y-%m-%d").date()
        return parsed.isoformat()
    except ValueError as exc:
        raise ValidationError("Invalid date format. Expected YYYY-MM-DD.", 400) from exc


def _validate_month(value: str) -> str:
    raw = (value or "").strip()
    try:
        datetime.strptime(raw + "-01", "%Y-%m-%d")
        if len(raw) != 7:
            raise ValueError("Invalid length")
        return raw
    except ValueError as exc:
        raise ValidationError("Invalid month format. Expected YYYY-MM.", 400) from exc


class FinanceService:
    """Coordinates transactions, budgets, alerts, analytics, and DSA structures."""

    def __init__(self, db: DatabaseManager, categorizer: SmartCategorizer) -> None:
        self.db = db
        self.categorizer = categorizer
        self._lock = threading.Lock()
        self._undo_stacks: dict[int, UndoStack] = {}
        self._notification_queue = NotificationQueue()

    def _stack_for(self, user_id: int) -> UndoStack:
        with self._lock:
            if user_id not in self._undo_stacks:
                self._undo_stacks[user_id] = UndoStack(max_size=50)
            return self._undo_stacks[user_id]

    def list_categories(self) -> list[dict[str, Any]]:
        return self.db.fetch_all(
            "SELECT id, name, type, color, icon, is_default FROM categories ORDER BY id ASC"
        )

    def _resolve_category(
        self,
        category_id: Any = None,
        category_name: str | None = None,
        title: str = "",
    ) -> dict[str, Any]:
        if category_id is not None and str(category_id).strip() != "":
            cat = self.db.fetch_one(
                "SELECT id, name, type, color, icon FROM categories WHERE id = %s",
                (int(category_id),),
            )
            if cat is None:
                raise ValidationError("Selected category does not exist.", 404)
            return cat

        if category_name and category_name.strip():
            cat = self.db.fetch_one(
                "SELECT id, name, type, color, icon FROM categories WHERE LOWER(name) = LOWER(%s)",
                (category_name.strip(),),
            )
            if cat is not None:
                return cat

        # Fallback to ML auto-categorizer if title is supplied
        if title.strip():
            pred = self.categorizer.predict(title)
            cat = self.db.fetch_one(
                "SELECT id, name, type, color, icon FROM categories WHERE LOWER(name) = LOWER(%s)",
                (pred["category"],),
            )
            if cat is not None:
                return cat

        fallback = self.db.fetch_one(
            "SELECT id, name, type, color, icon FROM categories WHERE name = %s",
            ("Other",),
        )
        if fallback is None:
            raise ValidationError("No categories configured in database.", 500)
        return fallback

    def _fetch_user_transactions_array(self, user_id: int) -> TransactionArray:
        rows = self.db.fetch_all(
            """
            SELECT
                t.id,
                t.user_id,
                t.category_id,
                c.name AS category_name,
                c.color AS category_color,
                c.icon AS category_icon,
                t.title,
                t.type,
                t.amount,
                t.txn_date,
                t.payment_method,
                t.notes,
                t.created_at,
                t.updated_at
            FROM transactions t
            JOIN categories c ON t.category_id = c.id
            WHERE t.user_id = %s
            ORDER BY t.id ASC
            """,
            (user_id,),
        )
        arr = TransactionArray(initial_capacity=max(16, len(rows)))
        arr.extend(rows)
        return arr

    def get_transaction_by_id(self, user_id: int, txn_id: int) -> dict[str, Any] | None:
        return self.db.fetch_one(
            """
            SELECT
                t.id,
                t.user_id,
                t.category_id,
                c.name AS category_name,
                c.color AS category_color,
                c.icon AS category_icon,
                t.title,
                t.type,
                t.amount,
                t.txn_date,
                t.payment_method,
                t.notes,
                t.created_at,
                t.updated_at
            FROM transactions t
            JOIN categories c ON t.category_id = c.id
            WHERE t.id = %s AND t.user_id = %s
            """,
            (txn_id, user_id),
        )

    def list_transactions(
        self,
        user_id: int,
        search: str = "",
        category: str = "",
        txn_type: str = "",
        start_date: str = "",
        end_date: str = "",
        sort_by: str = "date",
        sort_order: str = "desc",
    ) -> dict[str, Any]:
        arr = self._fetch_user_transactions_array(user_id)
        records = arr.to_list()

        # Compute full-ledger KPIs using TransactionArray before view filters
        total_income = 0.0
        total_expenses = 0.0
        for row in records:
            amt = float(row["amount"])
            if row["type"] == "income":
                total_income += amt
            else:
                total_expenses += amt

        # Apply optional filters
        filtered = records
        if category and category.lower() != "all":
            cat_lower = category.strip().lower()
            filtered = [
                r
                for r in filtered
                if str(r.get("category_name", "")).lower() == cat_lower
                or str(r.get("category_id", "")) == category
            ]
        if txn_type and txn_type.lower() in ("income", "expense"):
            filtered = [r for r in filtered if r.get("type") == txn_type.lower()]
        if start_date:
            s_date = _validate_iso_date(start_date)
            filtered = [r for r in filtered if str(r.get("txn_date", "")) >= s_date]
        if end_date:
            e_date = _validate_iso_date(end_date)
            filtered = [r for r in filtered if str(r.get("txn_date", "")) <= e_date]

        search_metrics: dict[str, Any] = {"mode": "all", "comparisons": 0}
        if search.strip():
            filtered, search_metrics = smart_search_transactions(filtered, search)

        reverse = (sort_order or "desc").lower() != "asc"
        sorted_records, sort_metrics = merge_sort(filtered, sort_by=sort_by or "date", reverse=reverse)

        balance = total_income - total_expenses
        savings_rate = ((balance / total_income) * 100.0) if total_income > 0 else 0.0

        return {
            "transactions": sorted_records,
            "count": len(sorted_records),
            "total_count": len(records),
            "summary": {
                "total_income": round(total_income, 2),
                "total_expenses": round(total_expenses, 2),
                "balance": round(balance, 2),
                "savings_rate": round(savings_rate, 2),
            },
            "dsa_telemetry": {
                "array": arr.stats(),
                "search": search_metrics,
                "sort": sort_metrics,
                "undo_stack_depth": len(self._stack_for(user_id)),
            },
        }

    def create_transaction(self, user_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        title = (payload.get("title") or "").strip()
        if not title:
            raise ValidationError("Transaction title is required.", 400)

        txn_type = (payload.get("type") or "expense").strip().lower()
        if txn_type not in ("income", "expense"):
            raise ValidationError("Transaction type must be 'income' or 'expense'.", 400)

        try:
            amount = round(float(payload.get("amount", 0)), 2)
        except (TypeError, ValueError) as exc:
            raise ValidationError("Amount must be a valid number.", 400) from exc
        if amount <= 0:
            raise ValidationError("Amount must be greater than zero.", 400)

        txn_date = _validate_iso_date(payload.get("txn_date") or date.today().isoformat())
        payment_method = (payload.get("payment_method") or "UPI").strip()[:50]
        notes = (payload.get("notes") or "").strip()[:500]

        category = self._resolve_category(
            category_id=payload.get("category_id"),
            category_name=payload.get("category") or payload.get("category_name"),
            title=title,
        )

        txn_id = self.db.execute(
            """
            INSERT INTO transactions
                (user_id, category_id, title, type, amount, txn_date, payment_method, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (user_id, category["id"], title, txn_type, amount, txn_date, payment_method, notes),
        )
        created = self.get_transaction_by_id(user_id, txn_id)
        assert created is not None

        self._stack_for(user_id).push(
            UndoAction(action="CREATE", txn_id=txn_id, before=None, after=created)
        )

        triggered_alerts: list[dict[str, Any]] = []
        if txn_type == "expense":
            triggered_alerts = self._evaluate_budget_alerts(
                user_id=user_id,
                category_id=category["id"],
                month=txn_date[:7],
            )

        return {"transaction": created, "alerts": triggered_alerts}

    def update_transaction(
        self, user_id: int, txn_id: int, payload: dict[str, Any]
    ) -> dict[str, Any]:
        existing = self.get_transaction_by_id(user_id, txn_id)
        if existing is None:
            raise ValidationError("Transaction not found.", 404)

        title = (payload.get("title") if "title" in payload else existing["title"]).strip()
        if not title:
            raise ValidationError("Transaction title cannot be empty.", 400)

        txn_type = (payload.get("type") if "type" in payload else existing["type"]).strip().lower()
        if txn_type not in ("income", "expense"):
            raise ValidationError("Transaction type must be 'income' or 'expense'.", 400)

        raw_amount = payload.get("amount") if "amount" in payload else existing["amount"]
        try:
            amount = round(float(raw_amount), 2)
        except (TypeError, ValueError) as exc:
            raise ValidationError("Amount must be a valid number.", 400) from exc
        if amount <= 0:
            raise ValidationError("Amount must be greater than zero.", 400)

        txn_date = _validate_iso_date(
            payload.get("txn_date") if "txn_date" in payload else existing["txn_date"]
        )
        payment_method = (
            payload.get("payment_method")
            if "payment_method" in payload
            else existing["payment_method"]
        ).strip()[:50]
        notes = (payload.get("notes") if "notes" in payload else existing["notes"]).strip()[:500]

        if any(k in payload for k in ("category_id", "category", "category_name")):
            category = self._resolve_category(
                category_id=payload.get("category_id"),
                category_name=payload.get("category") or payload.get("category_name"),
                title=title,
            )
            category_id = category["id"]
        else:
            category_id = existing["category_id"]

        self.db.execute(
            """
            UPDATE transactions
            SET category_id = %s,
                title = %s,
                type = %s,
                amount = %s,
                txn_date = %s,
                payment_method = %s,
                notes = %s
            WHERE id = %s AND user_id = %s
            """,
            (
                category_id,
                title,
                txn_type,
                amount,
                txn_date,
                payment_method,
                notes,
                txn_id,
                user_id,
            ),
        )
        updated = self.get_transaction_by_id(user_id, txn_id)
        assert updated is not None

        self._stack_for(user_id).push(
            UndoAction(action="UPDATE", txn_id=txn_id, before=existing, after=updated)
        )

        triggered_alerts: list[dict[str, Any]] = []
        if txn_type == "expense":
            triggered_alerts = self._evaluate_budget_alerts(
                user_id=user_id,
                category_id=category_id,
                month=txn_date[:7],
            )

        return {"transaction": updated, "alerts": triggered_alerts}

    def delete_transaction(self, user_id: int, txn_id: int) -> dict[str, Any]:
        existing = self.get_transaction_by_id(user_id, txn_id)
        if existing is None:
            raise ValidationError("Transaction not found.", 404)

        self.db.execute(
            "DELETE FROM transactions WHERE id = %s AND user_id = %s",
            (txn_id, user_id),
        )
        self._stack_for(user_id).push(
            UndoAction(action="DELETE", txn_id=txn_id, before=existing, after=None)
        )
        return {"deleted": existing}

    def undo_last_action(self, user_id: int) -> dict[str, Any]:
        stack = self._stack_for(user_id)
        action = stack.pop()
        if action is None:
            raise ValidationError("Nothing to undo.", 400)

        if action.action == "CREATE":
            self.db.execute(
                "DELETE FROM transactions WHERE id = %s AND user_id = %s",
                (action.txn_id, user_id),
            )
            return {
                "undone_action": "CREATE",
                "message": f"Reverted creation of '{action.after['title'] if action.after else action.txn_id}'.",
                "remaining_stack": len(stack),
            }

        if action.action == "UPDATE" and action.before is not None:
            prev = action.before
            self.db.execute(
                """
                UPDATE transactions
                SET category_id = %s, title = %s, type = %s, amount = %s,
                    txn_date = %s, payment_method = %s, notes = %s
                WHERE id = %s AND user_id = %s
                """,
                (
                    prev["category_id"],
                    prev["title"],
                    prev["type"],
                    prev["amount"],
                    prev["txn_date"],
                    prev["payment_method"],
                    prev["notes"],
                    action.txn_id,
                    user_id,
                ),
            )
            restored = self.get_transaction_by_id(user_id, action.txn_id)
            return {
                "undone_action": "UPDATE",
                "transaction": restored,
                "message": f"Restored previous version of '{prev['title']}'.",
                "remaining_stack": len(stack),
            }

        if action.action == "DELETE" and action.before is not None:
            prev = action.before
            new_id = self.db.execute(
                """
                INSERT INTO transactions
                    (user_id, category_id, title, type, amount, txn_date, payment_method, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    user_id,
                    prev["category_id"],
                    prev["title"],
                    prev["type"],
                    prev["amount"],
                    prev["txn_date"],
                    prev["payment_method"],
                    prev["notes"],
                ),
            )
            restored = self.get_transaction_by_id(user_id, new_id)
            return {
                "undone_action": "DELETE",
                "transaction": restored,
                "message": f"Restored deleted transaction '{prev['title']}'.",
                "remaining_stack": len(stack),
            }

        raise ValidationError("Unable to undo operation.", 400)

    def _category_month_spent(self, user_id: int, category_id: int, month: str) -> float:
        rows = self._fetch_user_transactions_array(user_id).to_list()
        total = 0.0
        for row in rows:
            if (
                row["type"] == "expense"
                and int(row["category_id"]) == int(category_id)
                and str(row["txn_date"])[:7] == month
            ):
                total += float(row["amount"])
        return round(total, 2)

    def _evaluate_budget_alerts(
        self, user_id: int, category_id: int, month: str
    ) -> list[dict[str, Any]]:
        budget = self.db.fetch_one(
            """
            SELECT b.id, b.user_id, b.category_id, b.month, b.monthly_limit, b.alert_threshold,
                   c.name AS category_name
            FROM budgets b
            JOIN categories c ON b.category_id = c.id
            WHERE b.user_id = %s AND b.category_id = %s AND b.month = %s
            """,
            (user_id, category_id, month),
        )
        if budget is None:
            return []

        spent = self._category_month_spent(user_id, category_id, month)
        limit_amt = float(budget["monthly_limit"])
        threshold_pct = float(budget["alert_threshold"])
        pct = (spent / limit_amt) * 100.0 if limit_amt > 0 else 0.0

        queued_item: QueuedNotification | None = None
        if pct >= 100.0:
            queued_item = QueuedNotification(
                user_id=user_id,
                budget_id=budget["id"],
                level="critical",
                message=(
                    f"Budget exceeded for {budget['category_name']} ({month}): "
                    f"spent ₹{spent:,.2f} of ₹{limit_amt:,.2f} ({pct:.1f}%)."
                ),
            )
        elif pct >= threshold_pct:
            queued_item = QueuedNotification(
                user_id=user_id,
                budget_id=budget["id"],
                level="warning",
                message=(
                    f"Approaching limit for {budget['category_name']} ({month}): "
                    f"spent ₹{spent:,.2f} of ₹{limit_amt:,.2f} ({pct:.1f}%)."
                ),
            )

        if queued_item is None:
            return []

        # Enqueue into FIFO NotificationQueue and drain into notifications table
        with self._lock:
            self._notification_queue.enqueue(queued_item)
            drained = self._notification_queue.drain()

        persisted: list[dict[str, Any]] = []
        for item in drained:
            notif_id = self.db.execute(
                """
                INSERT INTO notifications (user_id, budget_id, message, level, status, is_read)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (item.user_id, item.budget_id, item.message, item.level, "processed", 0),
            )
            row = self.db.fetch_one(
                "SELECT id, user_id, budget_id, message, level, status, is_read, created_at "
                "FROM notifications WHERE id = %s",
                (notif_id,),
            )
            if row:
                persisted.append(row)
        return persisted

    def upsert_budget(self, user_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        month = _validate_month(payload.get("month") or date.today().isoformat()[:7])
        category = self._resolve_category(
            category_id=payload.get("category_id"),
            category_name=payload.get("category") or payload.get("category_name"),
        )
        try:
            monthly_limit = round(float(payload.get("monthly_limit", 0)), 2)
        except (TypeError, ValueError) as exc:
            raise ValidationError("Monthly limit must be a valid number.", 400) from exc
        if monthly_limit <= 0:
            raise ValidationError("Monthly limit must be positive.", 400)

        try:
            alert_threshold = round(float(payload.get("alert_threshold", 80.0)), 2)
        except (TypeError, ValueError) as exc:
            raise ValidationError("Alert threshold must be a number.", 400) from exc
        if not (1.0 <= alert_threshold <= 100.0):
            raise ValidationError("Alert threshold must be between 1 and 100.", 400)

        existing = self.db.fetch_one(
            "SELECT id FROM budgets WHERE user_id = %s AND category_id = %s AND month = %s",
            (user_id, category["id"], month),
        )
        if existing is None:
            budget_id = self.db.execute(
                """
                INSERT INTO budgets (user_id, category_id, month, monthly_limit, alert_threshold)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (user_id, category["id"], month, monthly_limit, alert_threshold),
            )
        else:
            budget_id = existing["id"]
            self.db.execute(
                """
                UPDATE budgets
                SET monthly_limit = %s, alert_threshold = %s
                WHERE id = %s AND user_id = %s
                """,
                (monthly_limit, alert_threshold, budget_id, user_id),
            )

        alerts = self._evaluate_budget_alerts(user_id, category["id"], month)
        budgets = self.list_budgets(user_id, month=month)["budgets"]
        created_budget = next((b for b in budgets if b["id"] == budget_id), None)
        return {"budget": created_budget, "alerts": alerts}

    def list_budgets(self, user_id: int, month: str | None = None) -> dict[str, Any]:
        if month:
            clean_month = _validate_month(month)
            rows = self.db.fetch_all(
                """
                SELECT b.id, b.user_id, b.category_id, c.name AS category_name,
                       c.color AS category_color, b.month, b.monthly_limit,
                       b.alert_threshold, b.created_at
                FROM budgets b
                JOIN categories c ON b.category_id = c.id
                WHERE b.user_id = %s AND b.month = %s
                ORDER BY b.month DESC, c.name ASC
                """,
                (user_id, clean_month),
            )
        else:
            rows = self.db.fetch_all(
                """
                SELECT b.id, b.user_id, b.category_id, c.name AS category_name,
                       c.color AS category_color, b.month, b.monthly_limit,
                       b.alert_threshold, b.created_at
                FROM budgets b
                JOIN categories c ON b.category_id = c.id
                WHERE b.user_id = %s
                ORDER BY b.month DESC, c.name ASC
                """,
                (user_id,),
            )

        # Group user expenses by (month, category_id) using HashMap in O(n)
        txns = self._fetch_user_transactions_array(user_id).to_list()
        spend_map = HashMap(initial_capacity=32)
        for txn in txns:
            if txn["type"] != "expense":
                continue
            key = f"{str(txn['txn_date'])[:7]}::{txn['category_id']}"
            prev = spend_map.get(key, 0.0)
            spend_map.put(key, round(prev + float(txn["amount"]), 2))

        enriched: list[dict[str, Any]] = []
        for b in rows:
            key = f"{b['month']}::{b['category_id']}"
            spent = float(spend_map.get(key, 0.0))
            limit_amt = float(b["monthly_limit"])
            pct = round((spent / limit_amt) * 100.0, 2) if limit_amt > 0 else 0.0
            status = "safe"
            if pct >= 100.0:
                status = "exceeded"
            elif pct >= float(b["alert_threshold"]):
                status = "warning"

            enriched.append(
                {
                    **b,
                    "spent": round(spent, 2),
                    "remaining": round(limit_amt - spent, 2),
                    "utilization_pct": pct,
                    "status": status,
                }
            )
        return {"budgets": enriched}

    def delete_budget(self, user_id: int, budget_id: int) -> bool:
        affected = self.db.execute(
            "DELETE FROM budgets WHERE id = %s AND user_id = %s",
            (budget_id, user_id),
        )
        return affected > 0

    def list_notifications(self, user_id: int) -> dict[str, Any]:
        rows = self.db.fetch_all(
            """
            SELECT id, user_id, budget_id, message, level, status, is_read, created_at
            FROM notifications
            WHERE user_id = %s
            ORDER BY id DESC
            LIMIT 50
            """,
            (user_id,),
        )
        unread_count = sum(1 for r in rows if not bool(r["is_read"]))
        return {
            "notifications": rows,
            "unread_count": unread_count,
            "queue_stats": self._notification_queue.stats(),
        }

    def mark_notification_read(self, user_id: int, notif_id: int) -> bool:
        affected = self.db.execute(
            "UPDATE notifications SET is_read = 1 WHERE id = %s AND user_id = %s",
            (notif_id, user_id),
        )
        return affected > 0

    def mark_all_notifications_read(self, user_id: int) -> int:
        return self.db.execute(
            "UPDATE notifications SET is_read = 1 WHERE user_id = %s",
            (user_id,),
        )

    def get_monthly_analytics(self, user_id: int, year: str | None = None) -> dict[str, Any]:
        txns = self._fetch_user_transactions_array(user_id).to_list()
        month_map = HashMap(initial_capacity=32)
        total_income = 0.0
        total_expenses = 0.0

        for txn in txns:
            m_key = str(txn["txn_date"])[:7]
            if year and not m_key.startswith(year.strip()):
                continue
            amt = float(txn["amount"])
            bucket = month_map.get(m_key)
            if bucket is None:
                bucket = {
                    "month": m_key,
                    "income": 0.0,
                    "expenses": 0.0,
                    "net": 0.0,
                    "count": 0,
                }
                month_map.put(m_key, bucket)
            if txn["type"] == "income":
                bucket["income"] = round(bucket["income"] + amt, 2)
                total_income += amt
            else:
                bucket["expenses"] = round(bucket["expenses"] + amt, 2)
                total_expenses += amt
            bucket["net"] = round(bucket["income"] - bucket["expenses"], 2)
            bucket["count"] += 1

        monthly_list = [val for _, val in month_map.items()]
        monthly_list.sort(key=lambda item: item["month"])

        return {
            "monthly": monthly_list,
            "totals": {
                "income": round(total_income, 2),
                "expenses": round(total_expenses, 2),
                "balance": round(total_income - total_expenses, 2),
            },
            "dsa_telemetry": {
                "hash_map": month_map.stats(),
            },
        }

    def get_category_analytics(
        self,
        user_id: int,
        month: str | None = None,
        txn_type: str = "expense",
        top_k: int = 5,
    ) -> dict[str, Any]:
        txns = self._fetch_user_transactions_array(user_id).to_list()
        if month:
            clean_month = _validate_month(month)
            txns = [t for t in txns if str(t["txn_date"])[:7] == clean_month]

        grouped_map, hm_metrics = group_transactions_by_category(txns, txn_type=txn_type)
        category_rows: list[dict[str, Any]] = []
        grand_total = 0.0

        for _, summary in grouped_map.items():
            grand_total += float(summary["total_amount"])
            category_rows.append(
                {
                    "category": summary["category"],
                    "color": summary["color"],
                    "total_amount": summary["total_amount"],
                    "count": summary["count"],
                    "avg_amount": round(summary["total_amount"] / summary["count"], 2),
                    "max_expense": summary["max_expense"],
                }
            )

        for row in category_rows:
            row["share_pct"] = (
                round((row["total_amount"] / grand_total) * 100.0, 2) if grand_total > 0 else 0.0
            )

        ranked_categories, heap_cat_metrics = top_k_spending_categories(
            category_rows, k=max(1, len(category_rows))
        )
        top_ranked = ranked_categories[:top_k]
        highest_expenses, heap_exp_metrics = top_k_expenses(txns, k=5)

        return {
            "type": txn_type,
            "month": month,
            "grand_total": round(grand_total, 2),
            "categories": ranked_categories,
            "top_spending_categories": top_ranked,
            "highest_expenses": highest_expenses,
            "dsa_telemetry": {
                "hash_map": hm_metrics,
                "max_heap_categories": heap_cat_metrics,
                "max_heap_expenses": heap_exp_metrics,
            },
        }

    def get_dsa_structures_state(self, user_id: int) -> dict[str, Any]:
        arr = self._fetch_user_transactions_array(user_id)
        stack = self._stack_for(user_id)
        grouped, _ = group_transactions_by_category(arr.to_list(), txn_type="expense")
        return {
            "array": arr.stats(),
            "undo_stack": {
                "depth": len(stack),
                "recent_actions": stack.to_list()[:10],
            },
            "notification_queue": self._notification_queue.stats(),
            "hash_map": {
                **grouped.stats(),
                "bucket_distribution": grouped.bucket_distribution(),
            },
        }

    def seed_transactions(self, user_id: int, records: list[dict[str, Any]]) -> int:
        """Bulk-seed sample transactions for user (for 1,000-txn benchmark demos)."""
        categories = self.list_categories()
        cat_by_name = {c["name"].lower(): c["id"] for c in categories}
        default_cat_id = cat_by_name.get("other", categories[0]["id"])

        inserted = 0
        with self.db.connection() as conn:
            for item in records:
                cat_name = str(item.get("category_name") or item.get("category") or "Other").lower()
                cat_id = cat_by_name.get(cat_name, default_cat_id)
                params = (
                    user_id,
                    cat_id,
                    str(item.get("title", "Sample Transaction"))[:180],
                    item.get("type", "expense"),
                    round(float(item.get("amount", 100.0)), 2),
                    str(item.get("txn_date", date.today().isoformat()))[:10],
                    str(item.get("payment_method", "UPI"))[:50],
                    str(item.get("notes", ""))[:500],
                )
                sql = self.db._adapt_sql(
                    """
                    INSERT INTO transactions
                        (user_id, category_id, title, type, amount, txn_date, payment_method, notes)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """
                )
                if self.db.backend == "sqlite":
                    conn.execute(sql, params)
                else:
                    with conn.cursor() as cur:
                        cur.execute(sql, params)
                inserted += 1
        return inserted
