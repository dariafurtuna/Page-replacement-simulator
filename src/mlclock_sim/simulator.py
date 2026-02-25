from __future__ import annotations

from pathlib import Path
from time import perf_counter
from typing import Callable

from .policy_factory import create_policy
from .trace_parser import iter_trace_events
from .types import SimulationMetrics

ProgressCallback = Callable[[int, float], None]


def simulate_trace(
    trace_path: str | Path,
    *,
    algo: str,
    capacity: int,
    page_size: int = 4096,
    block_size: int = 512,
    lr: float = 0.01,
    verbose: bool = False,
    progress_every: int = 0,
    progress_cb: ProgressCallback | None = None,
) -> SimulationMetrics:
    if progress_every < 0:
        raise ValueError("progress_every must be >= 0")

    policy = create_policy(algo, capacity, lr=lr)
    metrics = SimulationMetrics()
    started = perf_counter()

    for event in iter_trace_events(
        trace_path,
        page_size=page_size,
        block_size=block_size,
        verbose=verbose,
    ):
        metrics.requests += 1
        result = policy.access(event.page_id, event.is_write, event.timestamp)

        if result.hit:
            metrics.hits += 1
        else:
            metrics.misses += 1
            metrics.storage_reads += 1
            if result.evicted_page_id is not None:
                if result.evicted_dirty:
                    metrics.storage_writes += 1
                    metrics.dirty_evictions += 1
                else:
                    metrics.clean_evictions += 1

        if len(policy) > capacity:
            raise AssertionError(
                f"Policy {algo} exceeded capacity: {len(policy)} > {capacity}"
            )

        if (
            progress_cb is not None
            and progress_every > 0
            and metrics.requests % progress_every == 0
        ):
            progress_cb(metrics.requests, perf_counter() - started)

    metrics.extra = policy.extra_metrics()
    return metrics
