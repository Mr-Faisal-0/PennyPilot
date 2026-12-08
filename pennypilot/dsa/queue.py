"""FIFO Queue implementation (linked-node / ring) for budget alert notifications."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class QueuedNotification:
    """Notification message queued for ordered FIFO processing."""

    user_id: int
    budget_id: int | None
    message: str
    level: str = "warning"  # "info" | "warning" | "critical"
    enqueued_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class _Node:
    __slots__ = ("value", "next")

    def __init__(self, value: QueuedNotification) -> None:
        self.value = value
        self.next: _Node | None = None


class NotificationQueue:
    """Singly-linked FIFO Queue guaranteeing strict O(1) enqueue and O(1) dequeue."""

    def __init__(self) -> None:
        self._head: _Node | None = None
        self._tail: _Node | None = None
        self._size: int = 0
        self.total_enqueued: int = 0
        self.total_dequeued: int = 0

    def __len__(self) -> int:
        return self._size

    def is_empty(self) -> bool:
        return self._size == 0

    def enqueue(self, item: QueuedNotification) -> None:
        """Add notification to the rear of the queue in O(1) time."""
        node = _Node(item)
        if self._tail is None:
            self._head = node
            self._tail = node
        else:
            self._tail.next = node
            self._tail = node
        self._size += 1
        self.total_enqueued += 1

    def dequeue(self) -> QueuedNotification | None:
        """Remove and return front notification in strict O(1) time."""
        if self._head is None:
            return None
        node = self._head
        self._head = node.next
        if self._head is None:
            self._tail = None
        self._size -= 1
        self.total_dequeued += 1
        return node.value

    def peek(self) -> QueuedNotification | None:
        """Return front notification without dequeuing in O(1) time."""
        return self._head.value if self._head is not None else None

    def drain(self) -> list[QueuedNotification]:
        """Dequeue all pending notifications in FIFO order in O(n) time."""
        items: list[QueuedNotification] = []
        while not self.is_empty():
            item = self.dequeue()
            if item is not None:
                items.append(item)
        return items

    def to_list(self) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        curr = self._head
        while curr is not None:
            result.append(curr.value.to_dict())
            curr = curr.next
        return result

    def stats(self) -> dict[str, Any]:
        return {
            "pending": self._size,
            "total_enqueued": self.total_enqueued,
            "total_dequeued": self.total_dequeued,
            "time_complexity": "O(1) enqueue / O(1) dequeue",
        }
