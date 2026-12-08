"""Unit tests for all PennyPilot Data Structures & Algorithms."""

from __future__ import annotations

import math
import pytest

from pennypilot.dsa import (
    HashMap,
    MaxHeap,
    NotificationQueue,
    QueuedNotification,
    TransactionArray,
    UndoAction,
    UndoStack,
    binary_search_by_amount,
    binary_search_by_date,
    binary_search_prefix,
    binary_search_range_by_amount,
    compare_linear_vs_binary,
    generate_synthetic_transactions,
    group_transactions_by_category,
    linear_search_by_amount,
    merge_sort,
    run_dsa_benchmark,
    smart_search_transactions,
    top_k_expenses,
    top_k_spending_categories,
)


def test_transaction_array_operations_and_resize():
    arr = TransactionArray(initial_capacity=4)
    assert len(arr) == 0
    for i in range(10):
        arr.append({"id": i, "amount": i * 100})
    assert len(arr) == 10
    assert arr.capacity >= 10
    assert arr.resizes >= 2
    assert arr.get(3)["id"] == 3

    removed = arr.delete_at(3)
    assert removed["id"] == 3
    assert len(arr) == 9
    assert arr.get(3)["id"] == 4

    with pytest.raises(IndexError):
        arr.get(99)


def test_hash_map_chaining_rehash_and_category_grouping():
    hm = HashMap(initial_capacity=8)
    for i in range(40):
        hm.put(f"cat_{i}", i * 10)
    assert len(hm) == 40
    assert hm.resizes >= 2
    assert hm.get("cat_25") == 250
    hm.put("cat_25", 999)
    assert hm.get("cat_25") == 999
    assert hm.delete("cat_25") is True
    assert hm.get("cat_25") is None
    assert hm.delete("missing") is False

    txns = [
        {"id": 1, "type": "expense", "category_name": "Food", "amount": 250.0, "category_color": "#F97316"},
        {"id": 2, "type": "expense", "category_name": "Food", "amount": 150.0, "category_color": "#F97316"},
        {"id": 3, "type": "expense", "category_name": "Travel", "amount": 500.0, "category_color": "#0EA5E9"},
        {"id": 4, "type": "income", "category_name": "Salary", "amount": 50000.0, "category_color": "#10B981"},
    ]
    grouped, metrics = group_transactions_by_category(txns, txn_type="expense")
    assert grouped.get("Food")["total_amount"] == 400.0
    assert grouped.get("Food")["count"] == 2
    assert grouped.get("Travel")["total_amount"] == 500.0
    assert grouped.get("Salary") is None
    assert metrics["operations"] == 3


def test_undo_stack_lifo_and_bound():
    stack = UndoStack(max_size=3)
    assert stack.is_empty() is True
    assert stack.pop() is None

    for idx in range(1, 5):
        stack.push(UndoAction(action="CREATE", txn_id=idx))
    assert len(stack) == 3  # oldest evicted
    assert stack.peek().txn_id == 4
    assert stack.pop().txn_id == 4
    assert stack.pop().txn_id == 3
    assert stack.pop().txn_id == 2
    assert stack.is_empty() is True


def test_notification_queue_fifo():
    q = NotificationQueue()
    assert q.is_empty() is True
    assert q.dequeue() is None

    q.enqueue(QueuedNotification(user_id=1, budget_id=1, message="First alert", level="warning"))
    q.enqueue(QueuedNotification(user_id=1, budget_id=2, message="Second alert", level="critical"))
    assert len(q) == 2
    assert q.peek().message == "First alert"

    drained = q.drain()
    assert [n.message for n in drained] == ["First alert", "Second alert"]
    assert q.is_empty() is True
    assert q.total_enqueued == 2
    assert q.total_dequeued == 2


def test_merge_sort_keys_and_stability():
    txns = [
        {"id": 1, "title": "Zomato", "amount": 300.0, "txn_date": "2026-12-03", "category_name": "Food"},
        {"id": 2, "title": "Uber", "amount": 300.0, "txn_date": "2026-12-01", "category_name": "Travel"},
        {"id": 3, "title": "Amazon", "amount": 1200.0, "txn_date": "2026-12-02", "category_name": "Shopping"},
    ]
    by_amt, metrics = merge_sort(txns, sort_by="amount", reverse=False)
    assert [t["id"] for t in by_amt] == [2, 1, 3]
    assert metrics["comparisons"] > 0

    by_date_desc, _ = merge_sort(txns, sort_by="date", reverse=True)
    assert [t["id"] for t in by_date_desc] == [1, 3, 2]

    by_cat, _ = merge_sort(txns, sort_by="category", reverse=False)
    assert [t["category_name"] for t in by_cat] == ["Food", "Shopping", "Travel"]


def test_binary_search_variants_and_1000_comparison():
    dataset = generate_synthetic_transactions(count=1000, seed=42)
    sorted_amt, _ = merge_sort(dataset, sort_by="amount", reverse=False)

    probe = sorted_amt[640]["amount"]
    lin_hits, lin_m = linear_search_by_amount(sorted_amt, probe)
    bin_hits, bin_m = binary_search_by_amount(sorted_amt, probe)
    assert len(bin_hits) == len(lin_hits) >= 1
    assert bin_m["comparisons"] <= math.ceil(math.log2(1000)) + len(bin_hits) + 2
    assert bin_m["comparisons"] < lin_m["comparisons"] / 10

    range_hits, _ = binary_search_range_by_amount(sorted_amt, 500.0, 1500.0)
    assert len(range_hits) > 0
    assert all(500.0 <= t["amount"] <= 1500.0 for t in range_hits)

    sorted_dates, _ = merge_sort(dataset, sort_by="date", reverse=False)
    target_date = sorted_dates[500]["txn_date"]
    date_hits, _ = binary_search_by_date(sorted_dates, target_date)
    assert len(date_hits) >= 1
    assert all(t["txn_date"] == target_date for t in date_hits)

    sorted_titles, _ = merge_sort(dataset, sort_by="title", reverse=False)
    prefix_hits, _ = binary_search_prefix(sorted_titles, "Swiggy", field="title")
    assert all(t["title"].lower().startswith("swiggy") for t in prefix_hits)

    smart_amt_hits, smart_m = smart_search_transactions(dataset, f"₹{probe}")
    assert len(smart_amt_hits) == len(bin_hits)
    assert smart_m["mode"] == "binary_amount"

    comp = compare_linear_vs_binary(dataset, trials=10)
    assert comp["binary"]["comparisons"] < comp["linear"]["comparisons"]


def test_max_heap_priority_queue():
    cats = [
        {"category": "Food", "total_amount": 4200.0},
        {"category": "Rent", "total_amount": 18000.0},
        {"category": "Travel", "total_amount": 1900.0},
        {"category": "Shopping", "total_amount": 6300.0},
    ]
    ranked, metrics = top_k_spending_categories(cats, k=3)
    assert [c["category"] for c in ranked] == ["Rent", "Shopping", "Food"]
    assert [c["rank"] for c in ranked] == [1, 2, 3]
    assert metrics["comparisons"] > 0

    txns = [
        {"id": 1, "type": "expense", "amount": 250.0, "title": "Coffee"},
        {"id": 2, "type": "income", "amount": 90000.0, "title": "Salary"},
        {"id": 3, "type": "expense", "amount": 15000.0, "title": "Rent"},
        {"id": 4, "type": "expense", "amount": 3200.0, "title": "Flight"},
    ]
    top_exp, _ = top_k_expenses(txns, k=2)
    assert [e["id"] for e in top_exp] == [3, 4]


def test_benchmark_runner():
    sample = generate_synthetic_transactions(count=150, seed=7)
    report = run_dsa_benchmark(sizes=[50, 200], user_transactions=sample)
    assert len(report["scaling_results"]) == 2
    assert report["live_dataset_analysis"]["n"] == 150
    assert report["stack_queue_verification"]["stack_lifo_top_action"] == "UPDATE"
