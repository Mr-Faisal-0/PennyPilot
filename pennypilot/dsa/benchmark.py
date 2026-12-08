"""Multi-scale DSA performance benchmark & time complexity verification suite."""

from __future__ import annotations

import random
import time
from datetime import date, timedelta
from typing import Any

from pennypilot.dsa.array_store import TransactionArray
from pennypilot.dsa.hash_map import group_transactions_by_category
from pennypilot.dsa.heap import top_k_expenses, top_k_spending_categories
from pennypilot.dsa.queue import NotificationQueue, QueuedNotification
from pennypilot.dsa.searching import compare_linear_vs_binary
from pennypilot.dsa.sorting import merge_sort
from pennypilot.dsa.stack import UndoAction, UndoStack

BENCHMARK_CATEGORIES = [
    ("Food", "#F97316", (60, 1800)),
    ("Travel", "#0EA5E9", (40, 4500)),
    ("Education", "#8B5CF6", (300, 18000)),
    ("Shopping", "#EC4899", (250, 8500)),
    ("Utilities & Bills", "#EAB308", (200, 4200)),
    ("Housing & Rent", "#6366F1", (6000, 22000)),
    ("Entertainment", "#14B8A6", (150, 2200)),
    ("Health & Wellness", "#EF4444", (180, 5000)),
]

SAMPLE_TITLES = {
    "Food": ["Swiggy Dinner", "Zomato Lunch", "Campus Canteen", "Fresh Groceries", "Chai & Snacks"],
    "Travel": ["Metro Card Recharge", "Uber Auto Ride", "Rapido Bike", "IRCTC Train Ticket", "Fuel Refill"],
    "Education": ["Course Textbook", "Udemy Bootcamp", "Exam Registration", "Cloud Lab Credits", "Stationery"],
    "Shopping": ["Amazon Electronics", "Myntra Apparel", "Flipkart Accessories", "Backpack", "Shoes"],
    "Utilities & Bills": ["Jio Fiber Wi-Fi", "Airtel Recharge", "Electricity Bill", "Water Bill", "LPG Cylinder"],
    "Housing & Rent": ["Monthly PG Rent", "Flat Maintenance", "Room Deposit", "Society Charges"],
    "Entertainment": ["BookMyShow Movie", "Spotify Premium", "Netflix Plan", "Gaming Pass"],
    "Health & Wellness": ["Apollo Pharmacy", "Gym Membership", "Dental Checkup", "Vitamins"],
}


def generate_synthetic_transactions(count: int = 1000, seed: int = 42) -> list[dict[str, Any]]:
    """Generate deterministic Indian Rupee transaction records for benchmarking."""
    rng = random.Random(seed)
    base_date = date(2026, 1, 1)
    records: list[dict[str, Any]] = []

    for idx in range(1, count + 1):
        is_income = idx % 14 == 0
        txn_date = (base_date + timedelta(days=rng.randint(0, 340))).isoformat()
        if is_income:
            cat_name, color = ("Salary", "#10B981") if idx % 28 == 0 else ("Freelance & Stipend", "#059669")
            title = "Monthly Salary Credit" if cat_name == "Salary" else "Freelance Sprint Payout"
            amount = round(rng.uniform(8000.0, 65000.0), 2)
            txn_type = "income"
        else:
            cat_name, color, (low, high) = rng.choice(BENCHMARK_CATEGORIES)
            title = rng.choice(SAMPLE_TITLES[cat_name])
            amount = round(rng.uniform(low, high), 2)
            txn_type = "expense"

        records.append(
            {
                "id": idx,
                "title": f"{title} #{idx}",
                "type": txn_type,
                "amount": amount,
                "txn_date": txn_date,
                "category_name": cat_name,
                "category_color": color,
                "payment_method": rng.choice(["UPI", "Debit Card", "NetBanking", "Cash"]),
                "notes": f"Benchmark sample #{idx}",
            }
        )
    return records


def run_dsa_benchmark(
    sizes: list[int] | None = None,
    user_transactions: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Execute end-to-end DSA benchmark across scaling sizes and return rich metrics."""
    scale_sizes = sizes or [100, 500, 1000, 5000, 10000]
    scaling_results: list[dict[str, Any]] = []

    for n in scale_sizes:
        dataset = generate_synthetic_transactions(count=n, seed=42)

        # 1. Array storage benchmark
        arr_start = time.perf_counter_ns()
        arr = TransactionArray(initial_capacity=16)
        arr.extend(dataset)
        arr_ns = time.perf_counter_ns() - arr_start

        # 2. Merge Sort by amount
        sorted_by_amt, sort_metrics = merge_sort(arr.to_list(), sort_by="amount", reverse=False)

        # 3. Linear vs Binary Search on sorted dataset
        search_comp = compare_linear_vs_binary(sorted_by_amt, trials=20)

        # 4. HashMap category aggregation
        hm_start = time.perf_counter_ns()
        grouped_map, hm_metrics = group_transactions_by_category(dataset, txn_type="expense")
        hm_ns = time.perf_counter_ns() - hm_start

        # 5. MaxHeap top spending categories & top expenses
        category_list = [val for _, val in grouped_map.items()]
        top_cats, heap_cat_metrics = top_k_spending_categories(category_list, k=5)
        top_exps, heap_exp_metrics = top_k_expenses(dataset, k=5)

        scaling_results.append(
            {
                "n": n,
                "array_load_ms": round(arr_ns / 1_000_000, 4),
                "array_resizes": arr.resizes,
                "merge_sort_ms": sort_metrics["duration_ms"],
                "merge_sort_comparisons": sort_metrics["comparisons"],
                "linear_search_us": search_comp["linear"]["avg_us"],
                "linear_comparisons": search_comp["linear"]["comparisons"],
                "binary_search_us": search_comp["binary"]["avg_us"],
                "binary_comparisons": search_comp["binary"]["comparisons"],
                "search_speedup": search_comp["speedup"],
                "comparison_reduction": search_comp["comparison_reduction_ratio"],
                "hashmap_group_ms": round(hm_ns / 1_000_000, 4),
                "hashmap_collisions": hm_metrics["hash_map_stats"]["collisions"],
                "heap_top_categories_us": round(heap_cat_metrics["duration_ns"] / 1_000, 3),
                "heap_top_expenses_us": round(heap_exp_metrics["duration_ns"] / 1_000, 3),
                "top_category": top_cats[0]["category"] if top_cats else None,
                "highest_expense": top_exps[0]["amount"] if top_exps else 0.0,
            }
        )

    # Stack & Queue operational verification
    stack = UndoStack(max_size=10)
    stack.push(UndoAction(action="CREATE", txn_id=1, after={"title": "Swiggy Order", "amount": 320}))
    stack.push(UndoAction(action="UPDATE", txn_id=1, before={"amount": 320}, after={"amount": 350}))
    popped = stack.pop()

    queue = NotificationQueue()
    queue.enqueue(QueuedNotification(user_id=1, budget_id=1, message="Food budget reached 85%", level="warning"))
    queue.enqueue(QueuedNotification(user_id=1, budget_id=2, message="Travel budget exceeded 100%", level="critical"))
    first_out = queue.dequeue()

    live_summary: dict[str, Any] | None = None
    if user_transactions is not None and len(user_transactions) > 0:
        live_search = compare_linear_vs_binary(user_transactions, trials=20)
        live_grouped, live_hm = group_transactions_by_category(user_transactions, txn_type="expense")
        live_cats = [v for _, v in live_grouped.items()]
        live_top_cats, _ = top_k_spending_categories(live_cats, k=5)
        live_top_exp, _ = top_k_expenses(user_transactions, k=5)
        live_summary = {
            "n": len(user_transactions),
            "search_comparison": live_search,
            "hash_map": live_hm["hash_map_stats"],
            "top_categories": live_top_cats,
            "highest_expense": live_top_exp[0] if live_top_exp else None,
        }

    return {
        "benchmark_sizes": scale_sizes,
        "scaling_results": scaling_results,
        "live_dataset_analysis": live_summary,
        "stack_queue_verification": {
            "stack_lifo_top_action": popped.action if popped else None,
            "queue_fifo_first_message": first_out.message if first_out else None,
        },
        "complexity_reference": [
            {
                "structure": "Array / Dynamic List",
                "operation": "Append / Indexed Read",
                "time_complexity": "O(1) amortized / O(1)",
                "space_complexity": "O(n)",
            },
            {
                "structure": "Hash Map (FNV-1a Chaining)",
                "operation": "Group Expenses by Category",
                "time_complexity": "O(n) total, O(1) avg lookup",
                "space_complexity": "O(c) categories",
            },
            {
                "structure": "Stack (LIFO)",
                "operation": "Push / Undo Transaction Action",
                "time_complexity": "O(1)",
                "space_complexity": "O(k) history limit",
            },
            {
                "structure": "Queue (FIFO Linked)",
                "operation": "Enqueue / Process Budget Alert",
                "time_complexity": "O(1)",
                "space_complexity": "O(m) pending alerts",
            },
            {
                "structure": "Merge Sort (Bottom-Up)",
                "operation": "Sort Transactions (Date/Amount/Category)",
                "time_complexity": "O(n log n) worst-case",
                "space_complexity": "O(n)",
            },
            {
                "structure": "Binary Search",
                "operation": "Find Amount/Date/Prefix in Sorted Data",
                "time_complexity": "O(log n)",
                "space_complexity": "O(1)",
            },
            {
                "structure": "Linear Search (Baseline)",
                "operation": "Unsorted Sequential Scan",
                "time_complexity": "O(n)",
                "space_complexity": "O(1)",
            },
            {
                "structure": "Binary Max-Heap / Priority Queue",
                "operation": "Extract Top-K Spending Categories",
                "time_complexity": "O(c + k log c)",
                "space_complexity": "O(c)",
            },
        ],
    }
