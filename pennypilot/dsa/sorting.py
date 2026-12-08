"""Stable O(n log n) Merge Sort implementation for transactions."""

from __future__ import annotations

import time
from typing import Any, Callable


def _extract_sort_key(sort_by: str) -> Callable[[dict[str, Any]], Any]:
    """Return comparison key extractor for supported transaction fields."""
    key_name = (sort_by or "date").lower()
    if key_name in ("date", "txn_date"):
        return lambda t: (str(t.get("txn_date", "")), int(t.get("id", 0)))
    if key_name == "amount":
        return lambda t: (float(t.get("amount", 0.0)), str(t.get("txn_date", "")))
    if key_name in ("category", "category_name"):
        return lambda t: (
            str(t.get("category_name") or t.get("category") or "").lower(),
            float(t.get("amount", 0.0)),
        )
    if key_name == "title":
        return lambda t: (str(t.get("title", "")).lower(), str(t.get("txn_date", "")))
    raise ValueError(f"Unsupported sort key: {sort_by}")


def merge_sort(
    items: list[dict[str, Any]],
    sort_by: str = "date",
    reverse: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Sort transaction dictionaries using stable bottom-up Merge Sort.

    Time Complexity: O(n log n) worst, average, and best case.
    Space Complexity: O(n) auxiliary merge buffer.
    """
    start_ns = time.perf_counter_ns()
    n = len(items)
    if n <= 1:
        elapsed_ns = time.perf_counter_ns() - start_ns
        return list(items), {
            "algorithm": "Merge Sort",
            "sort_by": sort_by,
            "order": "desc" if reverse else "asc",
            "n": n,
            "comparisons": 0,
            "merge_steps": 0,
            "duration_ns": elapsed_ns,
            "duration_ms": round(elapsed_ns / 1_000_000, 4),
            "time_complexity": "O(n log n)",
            "space_complexity": "O(n)",
        }

    key_fn = _extract_sort_key(sort_by)
    decorated = [(key_fn(item), idx, item) for idx, item in enumerate(items)]
    buffer = [None] * n
    comparisons = 0
    merge_steps = 0

    width = 1
    while width < n:
        for left in range(0, n, 2 * width):
            mid = min(left + width, n)
            right = min(left + 2 * width, n)
            if mid >= right:
                continue

            i, j, k = left, mid, left
            while i < mid and j < right:
                comparisons += 1
                left_key = decorated[i][0]
                right_key = decorated[j][0]
                take_left = (left_key >= right_key) if reverse else (left_key <= right_key)
                if take_left:
                    buffer[k] = decorated[i]
                    i += 1
                else:
                    buffer[k] = decorated[j]
                    j += 1
                k += 1
                merge_steps += 1

            while i < mid:
                buffer[k] = decorated[i]
                i += 1
                k += 1
                merge_steps += 1

            while j < right:
                buffer[k] = decorated[j]
                j += 1
                k += 1
                merge_steps += 1

            for idx in range(left, right):
                decorated[idx] = buffer[idx]  # type: ignore[assignment]

        width *= 2

    elapsed_ns = time.perf_counter_ns() - start_ns
    result = [entry[2] for entry in decorated]
    metrics = {
        "algorithm": "Merge Sort",
        "sort_by": sort_by,
        "order": "desc" if reverse else "asc",
        "n": n,
        "comparisons": comparisons,
        "merge_steps": merge_steps,
        "duration_ns": elapsed_ns,
        "duration_ms": round(elapsed_ns / 1_000_000, 4),
        "time_complexity": "O(n log n)",
        "space_complexity": "O(n)",
    }
    return result, metrics
