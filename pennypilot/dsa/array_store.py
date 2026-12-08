"""Array / Dynamic List structure for storing and indexing transaction records."""

from __future__ import annotations

from typing import Any, Iterator


class TransactionArray:
    """Contiguous array-backed container with explicit capacity tracking.

    Time Complexity:
    - append: O(1) amortized (O(n) on capacity doubling)
    - get(index): O(1)
    - delete_at(index): O(n)
    - find_by_id: O(n)
    Space Complexity: O(n)
    """

    def __init__(self, initial_capacity: int = 16) -> None:
        self._capacity: int = max(4, initial_capacity)
        self._size: int = 0
        self._data: list[Any] = [None] * self._capacity
        self.resizes: int = 0

    def __len__(self) -> int:
        return self._size

    def __iter__(self) -> Iterator[Any]:
        for i in range(self._size):
            yield self._data[i]

    @property
    def capacity(self) -> int:
        return self._capacity

    def _resize(self, new_capacity: int) -> None:
        new_buffer: list[Any] = [None] * new_capacity
        for i in range(self._size):
            new_buffer[i] = self._data[i]
        self._data = new_buffer
        self._capacity = new_capacity
        self.resizes += 1

    def append(self, item: Any) -> None:
        """Append a transaction record at the end in amortized O(1) time."""
        if self._size >= self._capacity:
            self._resize(self._capacity * 2)
        self._data[self._size] = item
        self._size += 1

    def extend(self, items: list[Any]) -> None:
        for item in items:
            self.append(item)

    def get(self, index: int) -> Any:
        """Return record at index in O(1) time."""
        if index < 0 or index >= self._size:
            raise IndexError(f"Index {index} out of bounds for size {self._size}")
        return self._data[index]

    def set(self, index: int, item: Any) -> None:
        """Overwrite record at index in O(1) time."""
        if index < 0 or index >= self._size:
            raise IndexError(f"Index {index} out of bounds for size {self._size}")
        self._data[index] = item

    def delete_at(self, index: int) -> Any:
        """Remove and return record at index, shifting trailing elements in O(n)."""
        if index < 0 or index >= self._size:
            raise IndexError(f"Index {index} out of bounds for size {self._size}")
        removed = self._data[index]
        for i in range(index, self._size - 1):
            self._data[i] = self._data[i + 1]
        self._data[self._size - 1] = None
        self._size -= 1
        return removed

    def to_list(self) -> list[Any]:
        """Return a dense Python list copy of active elements in O(n)."""
        return [self._data[i] for i in range(self._size)]

    def stats(self) -> dict[str, Any]:
        return {
            "size": self._size,
            "capacity": self._capacity,
            "resizes": self.resizes,
            "utilization": round(self._size / self._capacity, 3) if self._capacity else 0.0,
        }
