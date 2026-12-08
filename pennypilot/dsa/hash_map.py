"""Custom Hash Map implementation with separate chaining for O(1) category grouping."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterator


@dataclass
class _Entry:
    key: str
    value: Any


class HashMap:
    """Separate-chaining Hash Table using FNV-1a 32-bit hashing.

    Time Complexity:
    - put / get / delete: O(1) average, O(n) worst-case
    - resize: O(n) amortized across insertions (triggered at load factor > 0.75)
    Space Complexity: O(n + m) where m is bucket count
    """

    def __init__(self, initial_capacity: int = 16) -> None:
        self._capacity: int = max(8, initial_capacity)
        self._buckets: list[list[_Entry]] = [[] for _ in range(self._capacity)]
        self._size: int = 0
        self.collisions: int = 0
        self.resizes: int = 0

    def __len__(self) -> int:
        return self._size

    def __contains__(self, key: str) -> bool:
        return self.get(key) is not None

    def __iter__(self) -> Iterator[str]:
        for bucket in self._buckets:
            for entry in bucket:
                yield entry.key

    @staticmethod
    def _fnv1a_hash(key: str) -> int:
        """Compute deterministic FNV-1a 32-bit hash for string keys."""
        h = 0x811C9DC5
        for ch in key.encode("utf-8"):
            h ^= ch
            h = (h * 0x01000193) & 0xFFFFFFFF
        return h

    def _bucket_index(self, key: str, capacity: int | None = None) -> int:
        cap = capacity if capacity is not None else self._capacity
        return self._fnv1a_hash(str(key)) % cap

    def _rehash(self, new_capacity: int) -> None:
        old_buckets = self._buckets
        self._capacity = new_capacity
        self._buckets = [[] for _ in range(new_capacity)]
        self._size = 0
        self.collisions = 0
        self.resizes += 1
        for bucket in old_buckets:
            for entry in bucket:
                self.put(entry.key, entry.value)

    def put(self, key: str, value: Any) -> None:
        """Insert or update key-value pair in O(1) average time."""
        k = str(key)
        idx = self._bucket_index(k)
        bucket = self._buckets[idx]
        for entry in bucket:
            if entry.key == k:
                entry.value = value
                return
        if len(bucket) > 0:
            self.collisions += 1
        bucket.append(_Entry(key=k, value=value))
        self._size += 1
        if (self._size / self._capacity) > 0.75:
            self._rehash(self._capacity * 2)

    def get(self, key: str, default: Any = None) -> Any:
        """Fetch value by key in O(1) average time."""
        k = str(key)
        idx = self._bucket_index(k)
        for entry in self._buckets[idx]:
            if entry.key == k:
                return entry.value
        return default

    def delete(self, key: str) -> bool:
        """Remove key from map if present; return True if deleted."""
        k = str(key)
        idx = self._bucket_index(k)
        bucket = self._buckets[idx]
        for i, entry in enumerate(bucket):
            if entry.key == k:
                bucket.pop(i)
                self._size -= 1
                return True
        return False

    def items(self) -> list[tuple[str, Any]]:
        """Return all (key, value) pairs in O(n + m)."""
        result: list[tuple[str, Any]] = []
        for bucket in self._buckets:
            for entry in bucket:
                result.append((entry.key, entry.value))
        return result

    def bucket_distribution(self) -> list[int]:
        """Return bucket chain lengths for inspection & visualization."""
        return [len(bucket) for bucket in self._buckets]

    def stats(self) -> dict[str, Any]:
        lengths = self.bucket_distribution()
        return {
            "size": self._size,
            "capacity": self._capacity,
            "load_factor": round(self._size / self._capacity, 3) if self._capacity else 0.0,
            "collisions": self.collisions,
            "resizes": self.resizes,
            "max_chain_length": max(lengths) if lengths else 0,
            "non_empty_buckets": sum(1 for x in lengths if x > 0),
        }


def group_transactions_by_category(
    transactions: list[dict[str, Any]],
    txn_type: str | None = "expense",
) -> tuple[HashMap, dict[str, Any]]:
    """Aggregate transactions by category name using HashMap in O(n) time."""
    grouped = HashMap(initial_capacity=32)
    probes = 0

    for txn in transactions:
        if txn_type and txn.get("type") != txn_type:
            continue
        category = str(txn.get("category_name") or txn.get("category") or "Other")
        probes += 1
        bucket = grouped.get(category)
        amount = float(txn.get("amount", 0.0))
        if bucket is None:
            grouped.put(
                category,
                {
                    "category": category,
                    "color": txn.get("category_color", "#10B981"),
                    "total_amount": round(amount, 2),
                    "count": 1,
                    "max_expense": round(amount, 2),
                    "transactions": [txn],
                },
            )
        else:
            bucket["total_amount"] = round(bucket["total_amount"] + amount, 2)
            bucket["count"] += 1
            if amount > bucket["max_expense"]:
                bucket["max_expense"] = round(amount, 2)
            bucket["transactions"].append(txn)

    metrics = {
        "operations": probes,
        "hash_map_stats": grouped.stats(),
        "time_complexity": "O(n)",
    }
    return grouped, metrics
