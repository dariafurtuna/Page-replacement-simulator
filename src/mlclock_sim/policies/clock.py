from __future__ import annotations

from dataclasses import dataclass

from ..types import AccessResult
from .base import CachePolicy


@dataclass
class _ClockEntry:
    page_id: int
    dirty: bool
    ref_bit: int = 1


class ClockPolicy(CachePolicy):
    def __init__(self, capacity: int) -> None:
        super().__init__(capacity)
        self._ring: list[_ClockEntry] = []
        self._index: dict[int, int] = {}
        self._hand = 0

    def access(self, page_id: int, is_write: bool, timestamp: float) -> AccessResult:
        _ = timestamp
        idx = self._index.get(page_id)
        if idx is not None:
            entry = self._ring[idx]
            entry.ref_bit = 1
            if is_write:
                entry.dirty = True
            return AccessResult(hit=True)

        if len(self._ring) < self.capacity:
            self._ring.append(_ClockEntry(page_id=page_id, dirty=is_write, ref_bit=1))
            self._index[page_id] = len(self._ring) - 1
            return AccessResult(hit=False)

        victim_idx = self._find_victim_idx()
        victim = self._ring[victim_idx]
        del self._index[victim.page_id]
        self._ring[victim_idx] = _ClockEntry(page_id=page_id, dirty=is_write, ref_bit=1)
        self._index[page_id] = victim_idx
        self._hand = (victim_idx + 1) % self.capacity
        return AccessResult(
            hit=False,
            evicted_page_id=victim.page_id,
            evicted_dirty=victim.dirty,
        )

    def _find_victim_idx(self) -> int:
        while True:
            entry = self._ring[self._hand]
            if entry.ref_bit == 0:
                return self._hand
            entry.ref_bit = 0
            self._hand = (self._hand + 1) % self.capacity

    def __len__(self) -> int:
        return len(self._ring)
