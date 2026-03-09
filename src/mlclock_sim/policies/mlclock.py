from __future__ import annotations

from bisect import bisect_left, insort
from collections import deque
from dataclasses import dataclass
from typing import Deque

from ..types import AccessResult
from .base import CachePolicy


@dataclass
class _MLPage:
    page_id: int
    dirty: bool
    ref_bit: int
    ref_count: int
    last_access_ts: float


@dataclass
class _GhostEntry:
    page_id: int
    dirty: bool
    ref_count: int
    last_access_ts: float


class MLClockPolicy(CachePolicy):
    """
    ML-CLOCK implementation inspired by Cho & Kang (2021):
    - C-hand scans clean pages in CLOCK order.
    - D-hand scans dirty pages in increasing page_id order.
    - Perceptron prediction uses (reuse_distance, ref_count, bias).
    - Ghost queue stores recently evicted pages (size == capacity).
    """

    def __init__(
        self,
        capacity: int,
        *,
        lr: float = 0.01,
        wd: float = -1.0,
        wc: float = 1.5,
        wb: float = 1.0,
    ) -> None:
        super().__init__(capacity)
        self.lr = lr
        self.wd = wd
        self.wc = wc
        self.wb = wb

        self._ring: list[_MLPage] = []
        self._index: dict[int, int] = {}
        self._c_hand = 0

        self._dirty_ids: list[int] = []
        self._d_hand_pos = 0

        self._ghost_queue: Deque[int] = deque()
        self._ghost_map: dict[int, _GhostEntry] = {}

        self.total_predictions = 0
        self.total_labeled_predictions = 0
        self.mispredictions = 0
        self.eviction_predictions = 0

        self.debug_last_dirty_scan: list[int] = []
        self.debug_dirty_candidate_history: list[int] = []

    def access(self, page_id: int, is_write: bool, timestamp: float) -> AccessResult:
        idx = self._index.get(page_id)
        if idx is not None:
            page = self._ring[idx]
            self._learn(page.ref_count, page.last_access_ts, timestamp, vexpect=1)
            page.ref_bit = 1
            page.ref_count += 1
            page.last_access_ts = timestamp
            if is_write and not page.dirty:
                page.dirty = True
                self._add_dirty_id(page_id)
            return AccessResult(hit=True)

        ghost_entry = self._ghost_map.get(page_id)
        if ghost_entry is not None:
            self._learn(ghost_entry.ref_count, ghost_entry.last_access_ts, timestamp, vexpect=1)
            self._remove_from_ghost(page_id)

        if len(self._ring) < self.capacity:
            self._insert_page(page_id, is_write, timestamp)
            return AccessResult(hit=False)

        c_idx = self._find_clean_candidate_idx()
        d_idx = self._find_dirty_candidate_idx()
        victim_idx = self._choose_victim_idx(c_idx, d_idx, timestamp)
        victim = self._ring[victim_idx]

        if len(self._ghost_queue) >= self.capacity:
            tail_page_id = self._ghost_queue.pop()
            tail = self._ghost_map.pop(tail_page_id, None)
            if tail is not None:
                self._learn(tail.ref_count, tail.last_access_ts, timestamp, vexpect=0)

        self._add_to_ghost(victim)

        if victim.dirty:
            self._remove_dirty_id(victim.page_id)
        del self._index[victim.page_id]

        self._ring[victim_idx] = _MLPage(
            page_id=page_id,
            dirty=is_write,
            ref_bit=1,
            ref_count=1,
            last_access_ts=timestamp,
        )
        self._index[page_id] = victim_idx
        if is_write:
            self._add_dirty_id(page_id)

        return AccessResult(
            hit=False,
            evicted_page_id=victim.page_id,
            evicted_dirty=victim.dirty,
        )

    def _insert_page(self, page_id: int, is_write: bool, timestamp: float) -> None:
        self._ring.append(
            _MLPage(
                page_id=page_id,
                dirty=is_write,
                ref_bit=1,
                ref_count=1,
                last_access_ts=timestamp,
            )
        )
        self._index[page_id] = len(self._ring) - 1
        if is_write:
            self._add_dirty_id(page_id)

    def _find_clean_candidate_idx(self) -> int | None:
        if not self._ring:
            return None
        ring_len = len(self._ring)
        max_scan = max(1, ring_len * 2)
        scanned = 0
        while scanned < max_scan:
            idx = self._c_hand % ring_len
            self._c_hand = (self._c_hand + 1) % ring_len
            page = self._ring[idx]
            if page.dirty:
                scanned += 1
                continue
            if page.ref_bit == 0:
                return idx
            page.ref_bit = 0
            scanned += 1
        return None

    def _find_dirty_candidate_idx(self) -> int | None:
        if not self._dirty_ids:
            self.debug_last_dirty_scan = []
            return None

        self.debug_last_dirty_scan = []
        cycles = 0
        while cycles < max(1, len(self._dirty_ids) * 2):
            if not self._dirty_ids:
                return None
            if self._d_hand_pos >= len(self._dirty_ids):
                self._d_hand_pos = 0
            page_id = self._dirty_ids[self._d_hand_pos]
            self.debug_last_dirty_scan.append(page_id)
            self._d_hand_pos = (self._d_hand_pos + 1) % len(self._dirty_ids)

            idx = self._index.get(page_id)
            if idx is None:
                self._remove_dirty_id(page_id)
                cycles += 1
                continue

            page = self._ring[idx]
            if page.ref_bit == 0:
                self.debug_dirty_candidate_history.append(page.page_id)
                return idx
            page.ref_bit = 0
            cycles += 1

        if not self._dirty_ids:
            return None
        page_id = self._dirty_ids[self._d_hand_pos % len(self._dirty_ids)]
        idx = self._index.get(page_id)
        if idx is None:
            return None
        self.debug_dirty_candidate_history.append(page_id)
        return idx

    def _choose_victim_idx(
        self,
        c_idx: int | None,
        d_idx: int | None,
        timestamp: float,
    ) -> int:
        if c_idx is None and d_idx is None:
            return self._find_any_victim_idx()
        if c_idx is None:
            return d_idx  # type: ignore[return-value]
        if d_idx is None:
            return c_idx

        c_page = self._ring[c_idx]
        d_page = self._ring[d_idx]
        pred_c = self._predict(c_page.ref_count, c_page.last_access_ts, timestamp)
        pred_d = self._predict(d_page.ref_count, d_page.last_access_ts, timestamp)
        self.eviction_predictions += 2

        # Preference table from the paper:
        # C=0,D=0 -> evict C
        # C=0,D=1 -> evict C
        # C=1,D=0 -> evict D
        # C=1,D=1 -> evict C
        if pred_c == 1 and pred_d == 0:
            return d_idx

        # D not evicted => second chance for D-candidate.
        self._ring[d_idx].ref_bit = 1
        return c_idx

    def _find_any_victim_idx(self) -> int:
        if not self._ring:
            raise RuntimeError("No pages available to evict")
        ring_len = len(self._ring)
        while True:
            idx = self._c_hand % ring_len
            self._c_hand = (self._c_hand + 1) % ring_len
            page = self._ring[idx]
            if page.ref_bit == 0:
                return idx
            page.ref_bit = 0

    def _predict(self, ref_count: int, last_access_ts: float, now_ts: float) -> int:
        self.total_predictions += 1
        xd = (now_ts - last_access_ts) / max(1, len(self._ring))
        xc = float(ref_count)
        score = (xd * self.wd) + (xc * self.wc) + (1.0 * self.wb)
        return 1 if score >= 0 else 0

    def _learn(
        self,
        ref_count: int,
        last_access_ts: float,
        now_ts: float,
        *,
        vexpect: int,
    ) -> None:
        self.total_labeled_predictions += 1
        vpredict = self._predict(ref_count, last_access_ts, now_ts)
        if vpredict != vexpect:
            self.mispredictions += 1
        xd = (now_ts - last_access_ts) / max(1, len(self._ring))
        xc = float(ref_count)
        delta = self.lr * (vexpect - vpredict)
        self.wd += delta * xd
        self.wc += delta * xc
        self.wb += delta * 1.0

    def _add_to_ghost(self, page: _MLPage) -> None:
        if page.page_id in self._ghost_map:
            self._remove_from_ghost(page.page_id)
        entry = _GhostEntry(
            page_id=page.page_id,
            dirty=page.dirty,
            ref_count=page.ref_count,
            last_access_ts=page.last_access_ts,
        )
        self._ghost_map[entry.page_id] = entry
        self._ghost_queue.appendleft(entry.page_id)

    def _remove_from_ghost(self, page_id: int) -> None:
        self._ghost_map.pop(page_id, None)
        try:
            self._ghost_queue.remove(page_id)
        except ValueError:
            pass

    def _add_dirty_id(self, page_id: int) -> None:
        pos = bisect_left(self._dirty_ids, page_id)
        if pos < len(self._dirty_ids) and self._dirty_ids[pos] == page_id:
            return
        old_len = len(self._dirty_ids)
        insort(self._dirty_ids, page_id)
        if old_len > 0 and self._d_hand_pos >= pos:
            self._d_hand_pos += 1

    def _remove_dirty_id(self, page_id: int) -> None:
        pos = bisect_left(self._dirty_ids, page_id)
        if pos >= len(self._dirty_ids) or self._dirty_ids[pos] != page_id:
            return
        del self._dirty_ids[pos]
        if self._d_hand_pos > pos:
            self._d_hand_pos -= 1
        if self._dirty_ids:
            self._d_hand_pos %= len(self._dirty_ids)
        else:
            self._d_hand_pos = 0

    def __len__(self) -> int:
        return len(self._ring)

    @property
    def ghost_size(self) -> int:
        return len(self._ghost_queue)

    @property
    def dirty_ids(self) -> tuple[int, ...]:
        return tuple(self._dirty_ids)

    def extra_metrics(self) -> dict[str, float | int]:
        loss = 0.0
        if self.total_labeled_predictions > 0:
            loss = self.mispredictions / self.total_labeled_predictions
        return {
            "total_predictions": self.total_predictions,
            "total_labeled_predictions": self.total_labeled_predictions,
            "mispredictions": self.mispredictions,
            "loss": loss,
            "eviction_predictions": self.eviction_predictions,
            "wd": self.wd,
            "wc": self.wc,
            "wb": self.wb,
        }
