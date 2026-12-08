"""CLI script to run PennyPilot DSA performance benchmarks and complexity verification."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from pennypilot.dsa.benchmark import run_dsa_benchmark


def main() -> None:
    sample_path = ROOT_DIR / "data" / "sample_1000_transactions.json"
    sample_txns = None
    if sample_path.exists():
        sample_txns = json.loads(sample_path.read_text(encoding="utf-8"))

    report = run_dsa_benchmark(
        sizes=[100, 500, 1000, 5000, 10000],
        user_transactions=sample_txns,
    )

    print("=== PennyPilot DSA Performance Benchmark ===")
    print(
        f"{'N':>7} | {'MergeSort(ms)':>13} | {'Linear(us)':>10} | {'Binary(us)':>10} | "
        f"{'LinCmp':>7} | {'BinCmp':>6} | {'Speedup':>7} | {'Hash(ms)':>8}"
    )
    print("-" * 92)
    for row in report["scaling_results"]:
        print(
            f"{row['n']:>7} | {row['merge_sort_ms']:>13.4f} | {row['linear_search_us']:>10.3f} | "
            f"{row['binary_search_us']:>10.3f} | {row['linear_comparisons']:>7} | "
            f"{row['binary_comparisons']:>6} | {row['search_speedup']:>6.2f}x | {row['hashmap_group_ms']:>8.4f}"
        )

    if report["live_dataset_analysis"]:
        live = report["live_dataset_analysis"]
        print("\n=== 1,000-Transaction Sample Dataset Summary ===")
        print(
            f"Linear vs Binary Search: {live['search_comparison']['linear']['comparisons']} vs "
            f"{live['search_comparison']['binary']['comparisons']} comparisons "
            f"({live['search_comparison']['speedup']}x speedup)"
        )
        top_cat = live["top_categories"][0] if live["top_categories"] else {}
        print(
            f"Highest Spending Category (MaxHeap): {top_cat.get('category')} "
            f"(₹{top_cat.get('total_amount', 0):,.2f})"
        )
        high_exp = live["highest_expense"] or {}
        print(
            f"Highest Single Expense (MaxHeap): {high_exp.get('title')} "
            f"(₹{high_exp.get('amount', 0):,.2f})"
        )


if __name__ == "__main__":
    main()
