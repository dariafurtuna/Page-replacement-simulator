from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class TraceEvent:
    timestamp: float
    page_id: int
    is_write: bool
    pid: int = 0
    trace_row: int = 0
    request_page_index: int = 0
    request_page_count: int = 1


@dataclass
class AccessResult:
    hit: bool
    evicted_page_id: int | None = None
    evicted_dirty: bool = False


@dataclass
class SimulationMetrics:
    trace_rows: int = 0
    requests: int = 0
    hits: int = 0
    misses: int = 0
    storage_reads: int = 0
    storage_writes: int = 0
    dirty_evictions: int = 0
    clean_evictions: int = 0
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def hit_ratio(self) -> float:
        if self.requests == 0:
            return 0.0
        return self.hits / self.requests

    def to_row(self) -> dict[str, Any]:
        row: dict[str, Any] = {
            'trace_rows': self.trace_rows,
            'requests': self.requests,
            'hits': self.hits,
            'misses': self.misses,
            'hit_ratio': self.hit_ratio,
            'storage_reads': self.storage_reads,
            'storage_writes': self.storage_writes,
            'dirty_evictions': self.dirty_evictions,
            'clean_evictions': self.clean_evictions,
        }
        row.update(self.extra)
        return row
