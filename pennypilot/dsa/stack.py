"""LIFO Stack for maintaining recent transaction history and undo operations."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class UndoAction:
    """Represents a reversible mutation on a transaction record."""

    action: str  # "CREATE" | "UPDATE" | "DELETE"
    txn_id: int
    before: dict[str, Any] | None = None
    after: dict[str, Any] | None = None
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class UndoStack:
    """Bounded LIFO Stack supporting O(1) push, pop, and peek.

    Space Complexity: O(min(k, max_size))
    """

    def __init__(self, max_size: int = 50) -> None:
        self._max_size: int = max(1, max_size)
        self._items: list[UndoAction] = []

    def __len__(self) -> int:
        return len(self._items)

    def is_empty(self) -> bool:
        return len(self._items) == 0

    def push(self, item: UndoAction) -> None:
        """Push an undo record onto the top of the stack in O(1) amortized time."""
        if len(self._items) >= self._max_size:
            # Evict oldest entry when bounded capacity is reached
            self._items.pop(0)
        self._items.append(item)

    def pop(self) -> UndoAction | None:
        """Pop and return the most recent action in O(1) time."""
        if self.is_empty():
            return None
        return self._items.pop()

    def peek(self) -> UndoAction | None:
        """Return the top action without removing it in O(1) time."""
        if self.is_empty():
            return None
        return self._items[-1]

    def clear(self) -> None:
        self._items.clear()

    def to_list(self) -> list[dict[str, Any]]:
        """Return items ordered from top-of-stack (most recent) to bottom."""
        return [item.to_dict() for item in reversed(self._items)]
