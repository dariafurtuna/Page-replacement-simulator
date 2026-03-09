from __future__ import annotations

from dataclasses import dataclass
from heapq import heapify, heappop, heappush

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
        self._heap: list[tuple[int, int, int]] = []

    def access(self, page_id: int, is_write: bool, timestamp: float) -> AccessResult:
        _ = timestamp
        self._tick += 1
        entry = self._pages.get(page_id)
        if entry is not None:
            entry.freq += 1
            entry.last_touch = self._tick
            if is_write:
                entry.dirty = True
            heappush(self._heap, (entry.freq, entry.last_touch, page_id))
            self._compact_heap_if_needed()
            return AccessResult(hit=True)

        evicted_page_id = None
        evicted_dirty = False
        if len(self._pages) >= self.capacity:
            victim_page, victim_entry = self._pop_valid_victim()
            evicted_page_id = victim_page
            evicted_dirty = victim_entry.dirty
            del self._pages[victim_page]

        self._pages[page_id] = _LFUEntry(freq=1, last_touch=self._tick, dirty=is_write)
        heappush(self._heap, (1, self._tick, page_id))
        self._compact_heap_if_needed()
        return AccessResult(
            hit=False,
            evicted_page_id=evicted_page_id,
            evicted_dirty=evicted_dirty,
        )

    def _pop_valid_victim(self) -> tuple[int, _LFUEntry]:
        while self._heap:
            freq, last_touch, page_id = heappop(self._heap)
            entry = self._pages.get(page_id)
            if entry is None:
                continue
            if entry.freq != freq or entry.last_touch != last_touch:
                # Stale heap node from a previous access.
                continue
            return page_id, entry
        raise RuntimeError("LFU heap empty while cache has pages")

    def _compact_heap_if_needed(self) -> None:
        # Lazy deletion keeps stale nodes; compact periodically to cap memory.
        threshold = max(64, 4 * len(self._pages))
        if len(self._heap) <= threshold:
            return
        self._heap = [
            (entry.freq, entry.last_touch, page_id)
            for page_id, entry in self._pages.items()
        ]
        heapify(self._heap)

    def __len__(self) -> int:
        return len(self._pages)
