"""Binary Max-Heap / Priority Queue implementation for top spending categories."""

from __future__ import annotations

import time
from typing import Any


class MaxHeap:
    """Array-backed Binary Max-Heap implemented from scratch (no heapq).

    Priority is evaluated by `priority_key` (e.g. `total_amount` or `amount`).
    Time Complexity:
    - heapify (build_heap): O(n) via Floyd's bottom-up algorithm
    - push / pop: O(log n)
    - peek: O(1)
    - top_k extraction: O(n + k log n)
    """

    def __init__(self, priority_key: str = "total_amount") -> None:
        self._heap: list[dict[str, Any]] = []
        self._priority_key = priority_key
        self.comparisons: int = 0

    def __len__(self) -> int:
        return len(self._heap)

    def is_empty(self) -> bool:
        return len(self._heap) == 0

    def _priority(self, item: dict[str, Any]) -> float:
        return float(item.get(self._priority_key, 0.0))

    def _sift_up(self, idx: int) -> None:
        while idx > 0:
            parent = (idx - 1) // 2
            self.comparisons += 1
            if self._priority(self._heap[idx]) > self._priority(self._heap[parent]):
                self._heap[idx], self._heap[parent] = self._heap[parent], self._heap[idx]
                idx = parent
            else:
                break

    def _sift_down(self, idx: int) -> None:
        n = len(self._heap)
        while True:
            largest = idx
            left = 2 * idx + 1
            right = 2 * idx + 2

            if left < n:
                self.comparisons += 1
                if self._priority(self._heap[left]) > self._priority(self._heap[largest]):
                    largest = left

            if right < n:
                self.comparisons += 1
                if self._priority(self._heap[right]) > self._priority(self._heap[largest]):
                    largest = right

            if largest != idx:
                self._heap[idx], self._heap[largest] = self._heap[largest], self._heap[idx]
                idx = largest
            else:
                break

    def build_heap(self, items: list[dict[str, Any]]) -> None:
        """Build max-heap in O(n) time using bottom-up heapify."""
        self._heap = [dict(item) for item in items]
        for idx in range((len(self._heap) // 2) - 1, -1, -1):
            self._sift_down(idx)

    def push(self, item: dict[str, Any]) -> None:
        """Insert element in O(log n) time."""
        self._heap.append(dict(item))
        self._sift_up(len(self._heap) - 1)

    def peek(self) -> dict[str, Any] | None:
        """Return max-priority element without removal in O(1) time."""
        return self._heap[0] if self._heap else None

    def pop(self) -> dict[str, Any] | None:
        """Remove and return max-priority element in O(log n) time."""
        if not self._heap:
            return None
        top = self._heap[0]
        last = self._heap.pop()
        if self._heap:
            self._heap[0] = last
            self._sift_down(0)
        return top

    def top_k(self, k: int) -> list[dict[str, Any]]:
        """Extract top k elements in descending priority order in O(k log n)."""
        result: list[dict[str, Any]] = []
        for _ in range(min(max(0, k), len(self._heap))):
            item = self.pop()
            if item is not None:
                result.append(item)
        return result


def top_k_spending_categories(
    category_summaries: list[dict[str, Any]],
    k: int = 5,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Rank highest spending categories using Binary MaxHeap in O(c + k log c) time."""
    start_ns = time.perf_counter_ns()
    heap = MaxHeap(priority_key="total_amount")
    heap.build_heap(category_summaries)
    ranked = heap.top_k(k)
    for rank_idx, item in enumerate(ranked, start=1):
        item["rank"] = rank_idx
    elapsed_ns = time.perf_counter_ns() - start_ns
    return ranked, {
        "algorithm": "Binary Max-Heap / Priority Queue",
        "categories_count": len(category_summaries),
        "k": k,
        "comparisons": heap.comparisons,
        "duration_ns": elapsed_ns,
        "time_complexity": "O(c + k log c)",
    }


def top_k_expenses(
    transactions: list[dict[str, Any]],
    k: int = 5,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Find top k largest individual expense transactions using MaxHeap."""
    start_ns = time.perf_counter_ns()
    expenses = [t for t in transactions if t.get("type") == "expense"]
    heap = MaxHeap(priority_key="amount")
    heap.build_heap(expenses)
    top = heap.top_k(k)
    elapsed_ns = time.perf_counter_ns() - start_ns
    return top, {
        "algorithm": "Binary Max-Heap / Priority Queue",
        "n": len(expenses),
        "k": k,
        "comparisons": heap.comparisons,
        "duration_ns": elapsed_ns,
        "time_complexity": "O(n + k log n)",
    }
