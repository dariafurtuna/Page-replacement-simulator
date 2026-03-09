from __future__ import annotations

from bisect import bisect_left, insort
from dataclasses import dataclass

from ..types import AccessResult
from .base import CachePolicy


@dataclass
class _SpEntry:
    page_id: int
    dirty: bool
    ref_bit: int = 1


class SpClockPolicy(CachePolicy):
    """
    Flash-friendly CLOCK variant:
    - Prefer clean evictions when possible.
    - If a dirty victim is needed, pick pages in increasing page_id order to
      emulate sequential write-back patterns.
    """

    def __init__(self, capacity: int) -> None:
        super().__init__(capacity)
        self._ring: list[_SpEntry] = []
        self._index: dict[int, int] = {}
        self._hand = 0

        self._dirty_ids: list[int] = []
        self._dirty_hand_pos = 0

        self.debug_last_dirty_scan: list[int] = []

    def access(self, page_id: int, is_write: bool, timestamp: float) -> AccessResult:
        _ = timestamp
        idx = self._index.get(page_id)
        if idx is not None:
            entry = self._ring[idx]
            entry.ref_bit = 1
            if is_write and not entry.dirty:
                entry.dirty = True
                self._add_dirty_id(page_id)
            return AccessResult(hit=True)

        if len(self._ring) < self.capacity:
            self._insert_new_page(page_id, is_write)
            return AccessResult(hit=False)

        victim_idx = self._find_clean_victim_idx()
        if victim_idx is None:
            victim_idx = self._find_dirty_victim_idx()

        victim = self._ring[victim_idx]
        if victim.dirty:
            self._remove_dirty_id(victim.page_id)

        del self._index[victim.page_id]
        self._ring[victim_idx] = _SpEntry(page_id=page_id, dirty=is_write, ref_bit=1)
        self._index[page_id] = victim_idx
        if is_write:
            self._add_dirty_id(page_id)

        self._hand = (victim_idx + 1) % self.capacity
        return AccessResult(
            hit=False,
            evicted_page_id=victim.page_id,
            evicted_dirty=victim.dirty,
        )

    def _insert_new_page(self, page_id: int, is_write: bool) -> None:
        self._ring.append(_SpEntry(page_id=page_id, dirty=is_write, ref_bit=1))
        self._index[page_id] = len(self._ring) - 1
        if is_write:
            self._add_dirty_id(page_id)

    def _find_clean_victim_idx(self) -> int | None:
        scanned = 0
        max_scan = max(1, self.capacity * 2)
        while scanned < max_scan:
            entry = self._ring[self._hand]
            if entry.dirty:
                self._hand = (self._hand + 1) % self.capacity
                scanned += 1
                continue
            if entry.ref_bit == 0:
                idx = self._hand
                self._hand = (self._hand + 1) % self.capacity
                return idx
            entry.ref_bit = 0
            self._hand = (self._hand + 1) % self.capacity
            scanned += 1
        return None

    def _find_dirty_victim_idx(self) -> int:
        if not self._dirty_ids:
            # Fallback should be rare (all pages clean and clean scan failed).
            return self._find_any_victim_idx()

        self.debug_last_dirty_scan = []
        n = len(self._dirty_ids)
        scanned = 0
        while True:
            if not self._dirty_ids:
                return self._find_any_victim_idx()
            n = len(self._dirty_ids)
            if self._dirty_hand_pos >= n:
                self._dirty_hand_pos = 0
            page_id = self._dirty_ids[self._dirty_hand_pos]
            self.debug_last_dirty_scan.append(page_id)
            self._dirty_hand_pos = (self._dirty_hand_pos + 1) % n

            idx = self._index.get(page_id)
            if idx is None:
                self._remove_dirty_id(page_id)
                continue

            entry = self._ring[idx]
            if entry.ref_bit == 0:
                return idx
            entry.ref_bit = 0
            scanned += 1
            if scanned >= n * 2:
                # After two full cycles, anything is a valid victim.
                return idx

    def _find_any_victim_idx(self) -> int:
        while True:
            entry = self._ring[self._hand]
            if entry.ref_bit == 0:
                idx = self._hand
                self._hand = (self._hand + 1) % self.capacity
                return idx
            entry.ref_bit = 0
            self._hand = (self._hand + 1) % self.capacity

    def _add_dirty_id(self, page_id: int) -> None:
        pos = bisect_left(self._dirty_ids, page_id)
        if pos < len(self._dirty_ids) and self._dirty_ids[pos] == page_id:
            return
        old_len = len(self._dirty_ids)
        insort(self._dirty_ids, page_id)
        if old_len > 0 and self._dirty_hand_pos >= pos:
            self._dirty_hand_pos += 1

    def _remove_dirty_id(self, page_id: int) -> None:
        pos = bisect_left(self._dirty_ids, page_id)
        if pos >= len(self._dirty_ids) or self._dirty_ids[pos] != page_id:
            return
        del self._dirty_ids[pos]
        if self._dirty_hand_pos > pos:
            self._dirty_hand_pos -= 1
        if self._dirty_ids:
            self._dirty_hand_pos %= len(self._dirty_ids)
        else:
            self._dirty_hand_pos = 0

    def __len__(self) -> int:
        return len(self._ring)
