"""Data Structures & Algorithms package for PennyPilot."""

from pennypilot.dsa.array_store import TransactionArray
from pennypilot.dsa.benchmark import generate_synthetic_transactions, run_dsa_benchmark
from pennypilot.dsa.hash_map import HashMap, group_transactions_by_category
from pennypilot.dsa.heap import MaxHeap, top_k_expenses, top_k_spending_categories
from pennypilot.dsa.queue import NotificationQueue, QueuedNotification
from pennypilot.dsa.searching import (
    binary_search_by_amount,
    binary_search_by_date,
    binary_search_prefix,
    binary_search_range_by_amount,
    compare_linear_vs_binary,
    linear_search_by_amount,
    smart_search_transactions,
)
from pennypilot.dsa.sorting import merge_sort
from pennypilot.dsa.stack import UndoAction, UndoStack

__all__ = [
    "TransactionArray",
    "HashMap",
    "group_transactions_by_category",
    "UndoStack",
    "UndoAction",
    "NotificationQueue",
    "QueuedNotification",
    "merge_sort",
    "linear_search_by_amount",
    "binary_search_by_amount",
    "binary_search_range_by_amount",
    "binary_search_by_date",
    "binary_search_prefix",
    "smart_search_transactions",
    "compare_linear_vs_binary",
    "MaxHeap",
    "top_k_spending_categories",
    "top_k_expenses",
    "generate_synthetic_transactions",
    "run_dsa_benchmark",
]
