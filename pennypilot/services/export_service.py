"""CSV export utility with spreadsheet formula-injection sanitization."""

from __future__ import annotations

import csv
import io
from typing import Any


def _safe_csv_cell(value: Any) -> str:
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def export_transactions_csv(transactions: list[dict[str, Any]]) -> str:
    """Serialize transaction records into RFC-4180 CSV text."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "ID",
            "Date",
            "Title",
            "Category",
            "Type",
            "Amount (INR)",
            "Payment Method",
            "Notes",
        ]
    )
    for txn in transactions:
        writer.writerow(
            [
                txn.get("id", ""),
                _safe_csv_cell(txn.get("txn_date", "")),
                _safe_csv_cell(txn.get("title", "")),
                _safe_csv_cell(txn.get("category_name") or txn.get("category") or "Other"),
                _safe_csv_cell(txn.get("type", "")),
                f"{float(txn.get('amount', 0.0)):.2f}",
                _safe_csv_cell(txn.get("payment_method", "")),
                _safe_csv_cell(txn.get("notes", "")),
            ]
        )
    return output.getvalue()
