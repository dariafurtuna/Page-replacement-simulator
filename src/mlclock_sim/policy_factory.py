from __future__ import annotations

from .policies import (
    CachePolicy,
    ClockPolicy,
    FIFOPolicy,
    LFUPolicy,
    LRUPolicy,
    MLClockPolicy,
    SpClockPolicy,
)


def create_policy(
    name: str,
    capacity: int,
    *,
    lr: float = 0.01,
) -> CachePolicy:
    key = name.strip().lower()
    if key == "fifo":
        return FIFOPolicy(capacity)
    if key == "lru":
        return LRUPolicy(capacity)
    if key == "lfu":
        return LFUPolicy(capacity)
    if key == "clock":
        return ClockPolicy(capacity)
    if key in {"spclock", "sp.clock", "sp_clock"}:
        return SpClockPolicy(capacity)
    if key in {"mlclock", "ml-clock", "ml_clock"}:
        return MLClockPolicy(capacity, lr=lr)
    raise ValueError(f"Unknown algorithm: {name}")
