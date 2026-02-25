from .base import CachePolicy
from .clock import ClockPolicy
from .fifo import FIFOPolicy
from .lfu import LFUPolicy
from .lru import LRUPolicy
from .mlclock import MLClockPolicy
from .spclock import SpClockPolicy

__all__ = [
    "CachePolicy",
    "FIFOPolicy",
    "LRUPolicy",
    "LFUPolicy",
    "ClockPolicy",
    "SpClockPolicy",
    "MLClockPolicy",
]
