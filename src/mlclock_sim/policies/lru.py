from __future__ import annotations

from collections import OrderedDict

from ..types import AccessResult
from .base import CachePolicy


class LRUPolicy(CachePolicy):
    def __init__(self, capacity: int) -> None:
        super().__init__(capacity)
        self._pages: OrderedDict[int, bool] = OrderedDict()

    def access(self, page_id: int, is_write: bool, timestamp: float) -> AccessResult:
        _ = timestamp
        if page_id in self._pages:
            if is_write:
                self._pages[page_id] = True
            self._pages.move_to_end(page_id)
            return AccessResult(hit=True)

        evicted_page_id = None
        evicted_dirty = False
        if len(self._pages) >= self.capacity:
            evicted_page_id, evicted_dirty = self._pages.popitem(last=False)
        self._pages[page_id] = is_write
        return AccessResult(
            hit=False,
            evicted_page_id=evicted_page_id,
            evicted_dirty=evicted_dirty,
        )

    def __len__(self) -> int:
        return len(self._pages)
