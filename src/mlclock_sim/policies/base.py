from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..types import AccessResult


class CachePolicy(ABC):
    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be > 0")
        self.capacity = capacity

    @abstractmethod
    def access(self, page_id: int, is_write: bool, timestamp: float) -> AccessResult:
        """Process one request and return hit/miss + any eviction outcome."""

    @abstractmethod
    def __len__(self) -> int:
        """Return number of pages currently in cache."""

    def extra_metrics(self) -> dict[str, Any]:
        return {}
