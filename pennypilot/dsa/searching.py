"""Linear Search O(n) and Binary Search O(log n) implementations & comparison."""

from __future__ import annotations

import time
from typing import Any

from pennypilot.dsa.sorting import merge_sort


def linear_search_by_amount(
    transactions: list[dict[str, Any]],
    target_amount: float,
    tolerance: float = 0.005,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Scan all transactions sequentially to match target_amount in O(n) time."""
    start_ns = time.perf_counter_ns()
    matches: list[dict[str, Any]] = []
    comparisons = 0
    target = float(target_amount)

    for txn in transactions:
        comparisons += 1
        if abs(float(txn.get("amount", 0.0)) - target) <= tolerance:
            matches.append(txn)

    elapsed_ns = time.perf_counter_ns() - start_ns
    return matches, {
        "algorithm": "Linear Search",
        "n": len(transactions),
        "comparisons": comparisons,
        "matches": len(matches),
        "duration_ns": elapsed_ns,
        "duration_ms": round(elapsed_ns / 1_000_000, 4),
        "time_complexity": "O(n)",
    }


def binary_search_by_amount(
    sorted_transactions: list[dict[str, Any]],
    target_amount: float,
    tolerance: float = 0.005,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Find all transactions matching target_amount in amount-sorted data.

    Uses lower-bound binary search in O(log n) plus local duplicate expansion O(k).
    """
    start_ns = time.perf_counter_ns()
    n = len(sorted_transactions)
    target = float(target_amount)
    comparisons = 0

    if n == 0:
        elapsed_ns = time.perf_counter_ns() - start_ns
        return [], {
            "algorithm": "Binary Search",
            "n": 0,
            "comparisons": 0,
            "matches": 0,
            "duration_ns": elapsed_ns,
            "duration_ms": 0.0,
            "time_complexity": "O(log n)",
        }

    # Find leftmost index >= (target - tolerance)
    low, high = 0, n - 1
    first_idx = n
    lower_bound = target - tolerance

    while low <= high:
        mid = (low + high) // 2
        comparisons += 1
        mid_val = float(sorted_transactions[mid].get("amount", 0.0))
        if mid_val >= lower_bound:
            first_idx = mid
            high = mid - 1
        else:
            low = mid + 1

    matches: list[dict[str, Any]] = []
    idx = first_idx
    upper_bound = target + tolerance
    while idx < n:
        comparisons += 1
        val = float(sorted_transactions[idx].get("amount", 0.0))
        if val <= upper_bound:
            matches.append(sorted_transactions[idx])
            idx += 1
        else:
            break

    elapsed_ns = time.perf_counter_ns() - start_ns
    return matches, {
        "algorithm": "Binary Search",
        "n": n,
        "comparisons": comparisons,
        "matches": len(matches),
        "duration_ns": elapsed_ns,
        "duration_ms": round(elapsed_ns / 1_000_000, 4),
        "time_complexity": "O(log n)",
    }


def binary_search_range_by_amount(
    sorted_transactions: list[dict[str, Any]],
    min_amount: float,
    max_amount: float,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Find transactions with min_amount <= amount <= max_amount in O(log n + k)."""
    start_ns = time.perf_counter_ns()
    n = len(sorted_transactions)
    comparisons = 0
    if n == 0 or min_amount > max_amount:
        elapsed_ns = time.perf_counter_ns() - start_ns
        return [], {
            "algorithm": "Binary Search (Range)",
            "n": n,
            "comparisons": 0,
            "matches": 0,
            "duration_ns": elapsed_ns,
            "time_complexity": "O(log n + k)",
        }

    low, high = 0, n - 1
    start_idx = n
    while low <= high:
        mid = (low + high) // 2
        comparisons += 1
        if float(sorted_transactions[mid].get("amount", 0.0)) >= min_amount:
            start_idx = mid
            high = mid - 1
        else:
            low = mid + 1

    matches: list[dict[str, Any]] = []
    idx = start_idx
    while idx < n:
        comparisons += 1
        amt = float(sorted_transactions[idx].get("amount", 0.0))
        if amt <= max_amount:
            matches.append(sorted_transactions[idx])
            idx += 1
        else:
            break

    elapsed_ns = time.perf_counter_ns() - start_ns
    return matches, {
        "algorithm": "Binary Search (Range)",
        "n": n,
        "comparisons": comparisons,
        "matches": len(matches),
        "duration_ns": elapsed_ns,
        "time_complexity": "O(log n + k)",
    }


def binary_search_by_date(
    sorted_by_date: list[dict[str, Any]],
    target_date: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Find all transactions on an ISO date YYYY-MM-DD in date-sorted data."""
    start_ns = time.perf_counter_ns()
    n = len(sorted_by_date)
    comparisons = 0
    low, high = 0, n - 1
    first_idx = n

    while low <= high:
        mid = (low + high) // 2
        comparisons += 1
        mid_date = str(sorted_by_date[mid].get("txn_date", ""))
        if mid_date >= target_date:
            first_idx = mid
            high = mid - 1
        else:
            low = mid + 1

    matches: list[dict[str, Any]] = []
    idx = first_idx
    while idx < n and str(sorted_by_date[idx].get("txn_date", "")) == target_date:
        comparisons += 1
        matches.append(sorted_by_date[idx])
        idx += 1

    elapsed_ns = time.perf_counter_ns() - start_ns
    return matches, {
        "algorithm": "Binary Search (Date)",
        "n": n,
        "comparisons": comparisons,
        "matches": len(matches),
        "duration_ns": elapsed_ns,
        "time_complexity": "O(log n + k)",
    }


def binary_search_prefix(
    sorted_items: list[dict[str, Any]],
    prefix: str,
    field: str = "title",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Find records where `field` starts with `prefix` in lexicographically sorted data."""
    start_ns = time.perf_counter_ns()
    target = prefix.strip().lower()
    n = len(sorted_items)
    if not target or n == 0:
        elapsed_ns = time.perf_counter_ns() - start_ns
        return list(sorted_items) if not target else [], {
            "algorithm": "Binary Search (Prefix)",
            "n": n,
            "comparisons": 0,
            "matches": n if not target else 0,
            "duration_ns": elapsed_ns,
            "time_complexity": "O(log n + k)",
        }

    comparisons = 0
    low, high = 0, n - 1
    first_idx = n
    while low <= high:
        mid = (low + high) // 2
        comparisons += 1
        val = str(sorted_items[mid].get(field, "")).lower()
        if val >= target:
            first_idx = mid
            high = mid - 1
        else:
            low = mid + 1

    matches: list[dict[str, Any]] = []
    idx = first_idx
    while idx < n:
        comparisons += 1
        val = str(sorted_items[idx].get(field, "")).lower()
        if val.startswith(target):
            matches.append(sorted_items[idx])
            idx += 1
        else:
            break

    elapsed_ns = time.perf_counter_ns() - start_ns
    return matches, {
        "algorithm": "Binary Search (Prefix)",
        "n": n,
        "comparisons": comparisons,
        "matches": len(matches),
        "duration_ns": elapsed_ns,
        "time_complexity": "O(log n + k)",
    }


def smart_search_transactions(
    transactions: list[dict[str, Any]],
    query: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Search transactions by exact amount, title prefix, or substring across title/category.

    - Numeric query (e.g., '450' or '₹450'): sorts via Merge Sort and executes Binary Search.
    - Text query: compares Binary Search prefix match on sorted titles + substring fallback
      for mid-string terms (e.g., 'biryani' inside 'Swiggy Biryani') while reporting metrics.
    """
    q = (query or "").strip()
    if not q:
        return list(transactions), {
            "mode": "all",
            "algorithm": "Pass-through",
            "n": len(transactions),
            "comparisons": 0,
            "matches": len(transactions),
            "time_complexity": "O(1)",
        }

    numeric_candidate = q.replace("₹", "").replace(",", "").strip()
    try:
        target_amt = float(numeric_candidate)
        sorted_amt, _ = merge_sort(transactions, sort_by="amount", reverse=False)
        matches, b_metrics = binary_search_by_amount(sorted_amt, target_amt)
        _, l_metrics = linear_search_by_amount(transactions, target_amt)
        return matches, {
            **b_metrics,
            "mode": "binary_amount",
            "linear_comparisons": l_metrics["comparisons"],
            "linear_duration_ns": l_metrics["duration_ns"],
        }
    except ValueError:
        pass

    lower_q = q.lower()
    sorted_titles, _ = merge_sort(transactions, sort_by="title", reverse=False)
    prefix_matches, prefix_metrics = binary_search_prefix(sorted_titles, lower_q, field="title")

    seen_ids = {txn.get("id") for txn in prefix_matches}
    combined = list(prefix_matches)
    scan_comparisons = 0

    for txn in transactions:
        scan_comparisons += 1
        if txn.get("id") in seen_ids:
            continue
        title = str(txn.get("title", "")).lower()
        cat = str(txn.get("category_name") or txn.get("category") or "").lower()
        notes = str(txn.get("notes", "")).lower()
        if lower_q in title or lower_q in cat or lower_q in notes:
            combined.append(txn)
            seen_ids.add(txn.get("id"))

    return combined, {
        "mode": "smart_text",
        "algorithm": "Binary Prefix Search + Substring/Category Filter",
        "n": len(transactions),
        "binary_prefix_comparisons": prefix_metrics["comparisons"],
        "binary_prefix_matches": len(prefix_matches),
        "comparisons": prefix_metrics["comparisons"] + scan_comparisons,
        "matches": len(combined),
        "duration_ns": prefix_metrics["duration_ns"],
        "time_complexity": "O(log n + k) prefix / O(n) substring",
    }


def compare_linear_vs_binary(
    transactions: list[dict[str, Any]],
    target_amount: float | None = None,
    trials: int = 25,
) -> dict[str, Any]:
    """Benchmark Linear Search O(n) vs Binary Search O(log n) over sorted transactions."""
    if not transactions:
        return {
            "n": 0,
            "target_amount": 0.0,
            "linear": {"avg_ns": 0, "comparisons": 0},
            "binary": {"avg_ns": 0, "comparisons": 0},
            "speedup": 1.0,
            "comparison_reduction_ratio": 1.0,
        }

    sorted_txns, sort_metrics = merge_sort(transactions, sort_by="amount", reverse=False)
    if target_amount is None:
        # Pick an element near 75th percentile so linear search must scan most of the array
        probe_idx = max(0, int(len(sorted_txns) * 0.75) - 1)
        target_amount = float(sorted_txns[probe_idx].get("amount", 0.0))

    lin_total_ns = 0
    bin_total_ns = 0
    lin_comps = 0
    bin_comps = 0
    matches_count = 0

    for _ in range(max(1, trials)):
        lin_matches, lin_m = linear_search_by_amount(sorted_txns, target_amount)
        bin_matches, bin_m = binary_search_by_amount(sorted_txns, target_amount)
        lin_total_ns += lin_m["duration_ns"]
        bin_total_ns += bin_m["duration_ns"]
        lin_comps = lin_m["comparisons"]
        bin_comps = bin_m["comparisons"]
        matches_count = len(bin_matches)
        assert len(lin_matches) == len(bin_matches)

    lin_avg_ns = lin_total_ns / max(1, trials)
    bin_avg_ns = max(1.0, bin_total_ns / max(1, trials))

    return {
        "n": len(sorted_txns),
        "target_amount": round(float(target_amount), 2),
        "matches": matches_count,
        "trials": trials,
        "merge_sort_ms": sort_metrics["duration_ms"],
        "linear": {
            "avg_ns": round(lin_avg_ns, 1),
            "avg_us": round(lin_avg_ns / 1_000, 3),
            "comparisons": lin_comps,
            "complexity": "O(n)",
        },
        "binary": {
            "avg_ns": round(bin_avg_ns, 1),
            "avg_us": round(bin_avg_ns / 1_000, 3),
            "comparisons": bin_comps,
            "complexity": "O(log n)",
        },
        "speedup": round(lin_avg_ns / bin_avg_ns, 2),
        "comparison_reduction_ratio": round(lin_comps / max(1, bin_comps), 2),
    }
