from __future__ import annotations

from dataclasses import dataclass

from ..types import AccessResult
from .base import CachePolicy


@dataclass
class _LFUEntry:
    freq: int
    last_touch: int
    dirty: bool


class LFUPolicy(CachePolicy):
    """
    LFU with recency tie-break:
    lowest frequency is evicted first; ties broken by oldest last_touch.
    """

    def __init__(self, capacity: int) -> None:
        super().__init__(capacity)
        self._pages: dict[int, _LFUEntry] = {}
        self._tick = 0

    def access(self, page_id: int, is_write: bool, timestamp: float) -> AccessResult:
        _ = timestamp
        self._tick += 1
        entry = self._pages.get(page_id)
        if entry is not None:
            entry.freq += 1
            entry.last_touch = self._tick
            if is_write:
                entry.dirty = True
            return AccessResult(hit=True)

        evicted_page_id = None
        evicted_dirty = False
        if len(self._pages) >= self.capacity:
            victim_page, victim_entry = min(
                self._pages.items(),
                key=lambda item: (item[1].freq, item[1].last_touch),
            )
            evicted_page_id = victim_page
            evicted_dirty = victim_entry.dirty
            del self._pages[victim_page]

        self._pages[page_id] = _LFUEntry(freq=1, last_touch=self._tick, dirty=is_write)
        return AccessResult(
            hit=False,
            evicted_page_id=evicted_page_id,
            evicted_dirty=evicted_dirty,
        )

    def __len__(self) -> int:
        return len(self._pages)
