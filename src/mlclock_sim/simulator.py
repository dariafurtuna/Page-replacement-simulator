from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from time import perf_counter
from typing import Callable

from .policies import CachePolicy
from .policy_factory import create_policy
from .trace_parser import count_pid_requests, iter_trace_events
from .types import SimulationMetrics, TraceEvent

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
    scope: str = 'global',
    hybrid_local_ratio: float = 0.5,
) -> SimulationMetrics:
    if progress_every < 0:
        raise ValueError('progress_every must be >= 0')
    if scope not in {'global', 'local', 'hybrid'}:
        raise ValueError('scope must be one of: global, local, hybrid')
    if not (0.0 <= hybrid_local_ratio <= 1.0):
        raise ValueError('hybrid_local_ratio must be in [0,1]')

    if scope == 'global':
        return _simulate_global(
            trace_path,
            algo=algo,
            capacity=capacity,
            page_size=page_size,
            block_size=block_size,
            lr=lr,
            verbose=verbose,
            progress_every=progress_every,
            progress_cb=progress_cb,
        )
    if scope == 'local':
        return _simulate_local(
            trace_path,
            algo=algo,
            capacity=capacity,
            page_size=page_size,
            block_size=block_size,
            lr=lr,
            verbose=verbose,
            progress_every=progress_every,
            progress_cb=progress_cb,
        )
    return _simulate_hybrid(
        trace_path,
        algo=algo,
        capacity=capacity,
        page_size=page_size,
        block_size=block_size,
        lr=lr,
        verbose=verbose,
        progress_every=progress_every,
        progress_cb=progress_cb,
        hybrid_local_ratio=hybrid_local_ratio,
    )


def _simulate_global(
    trace_path: str | Path,
    *,
    algo: str,
    capacity: int,
    page_size: int,
    block_size: int,
    lr: float,
    verbose: bool,
    progress_every: int,
    progress_cb: ProgressCallback | None,
) -> SimulationMetrics:
    policy = create_policy(algo, capacity, lr=lr)
    metrics = SimulationMetrics()
    started = perf_counter()

    for event in iter_trace_events(
        trace_path,
        page_size=page_size,
        block_size=block_size,
        verbose=verbose,
    ):
        _record_trace_event(metrics, event)
        result = policy.access(event.page_id, event.is_write, event.timestamp)
        _apply_request_result(metrics, result)

        if len(policy) > capacity:
            raise AssertionError(
                f'Policy {algo} exceeded capacity: {len(policy)} > {capacity}'
            )
        _emit_progress(metrics.requests, started, progress_every, progress_cb)

    metrics.extra = policy.extra_metrics()
    metrics.extra['scope'] = 'global'
    return metrics


def _simulate_local(
    trace_path: str | Path,
    *,
    algo: str,
    capacity: int,
    page_size: int,
    block_size: int,
    lr: float,
    verbose: bool,
    progress_every: int,
    progress_cb: ProgressCallback | None,
) -> SimulationMetrics:
    pid_counts = count_pid_requests(
        trace_path,
        block_size=block_size,
        page_size=page_size,
        verbose=verbose,
    )
    if not pid_counts:
        pid_counts = {0: 1}
    quotas = _compute_pid_quotas(pid_counts, capacity)

    local_policies: dict[int, CachePolicy] = {
        pid: create_policy(algo, quota, lr=lr)
        for pid, quota in quotas.items()
        if quota > 0
    }
    local_membership: dict[int, set[int]] = {pid: set() for pid in local_policies}

    metrics = SimulationMetrics()
    started = perf_counter()

    for event in iter_trace_events(
        trace_path,
        page_size=page_size,
        block_size=block_size,
        verbose=verbose,
    ):
        _record_trace_event(metrics, event)
        policy = local_policies.get(event.pid)
        if policy is None:
            metrics.misses += 1
            metrics.storage_reads += 1
        else:
            result = policy.access(event.page_id, event.is_write, event.timestamp)
            _update_membership(local_membership[event.pid], event.page_id, result)
            _apply_request_result(metrics, result)

        _emit_progress(metrics.requests, started, progress_every, progress_cb)

    policies = list(local_policies.values())
    extra = _aggregate_policy_extra(policies)
    extra.update(
        {
            'scope': 'local',
            'pid_count': len(pid_counts),
            'local_active_pids': len(local_policies),
            'local_total_pages': sum(quotas.values()),
            'global_total_pages': 0,
        }
    )
    metrics.extra = extra
    return metrics


def _simulate_hybrid(
    trace_path: str | Path,
    *,
    algo: str,
    capacity: int,
    page_size: int,
    block_size: int,
    lr: float,
    verbose: bool,
    progress_every: int,
    progress_cb: ProgressCallback | None,
    hybrid_local_ratio: float,
) -> SimulationMetrics:
    pid_counts = count_pid_requests(
        trace_path,
        block_size=block_size,
        page_size=page_size,
        verbose=verbose,
    )
    if not pid_counts:
        pid_counts = {0: 1}

    local_pool = int(capacity * hybrid_local_ratio)
    local_pool = max(0, min(local_pool, capacity))
    global_pool = capacity - local_pool

    quotas = _compute_pid_quotas(pid_counts, local_pool)
    local_policies: dict[int, CachePolicy] = {
        pid: create_policy(algo, quota, lr=lr)
        for pid, quota in quotas.items()
        if quota > 0
    }
    local_membership: dict[int, set[int]] = {pid: set() for pid in local_policies}

    global_policy = (
        create_policy(algo, global_pool, lr=lr) if global_pool > 0 else None
    )
    global_membership: set[int] = set()

    metrics = SimulationMetrics()
    started = perf_counter()

    for event in iter_trace_events(
        trace_path,
        page_size=page_size,
        block_size=block_size,
        verbose=verbose,
    ):
        _record_trace_event(metrics, event)
        local_policy = local_policies.get(event.pid)
        local_set = local_membership.get(event.pid)

        in_local = (
            local_policy is not None
            and local_set is not None
            and event.page_id in local_set
        )
        in_global = global_policy is not None and event.page_id in global_membership

        if in_local:
            result = local_policy.access(event.page_id, event.is_write, event.timestamp)
            _update_membership(local_set, event.page_id, result)
            if not result.hit:
                raise AssertionError('Hybrid local membership desynchronized.')
            metrics.hits += 1
        elif in_global:
            result = global_policy.access(event.page_id, event.is_write, event.timestamp)
            _update_membership(global_membership, event.page_id, result)
            if not result.hit:
                raise AssertionError('Hybrid global membership desynchronized.')
            metrics.hits += 1
        else:
            metrics.misses += 1
            metrics.storage_reads += 1

            if local_policy is not None and local_set is not None:
                local_result = local_policy.access(
                    event.page_id,
                    event.is_write,
                    event.timestamp,
                )
                _update_membership(local_set, event.page_id, local_result)

                if local_result.evicted_page_id is not None:
                    if global_policy is not None:
                        spill_result = global_policy.access(
                            local_result.evicted_page_id,
                            local_result.evicted_dirty,
                            event.timestamp,
                        )
                        _update_membership(
                            global_membership,
                            local_result.evicted_page_id,
                            spill_result,
                        )
                        _apply_terminal_eviction(metrics, spill_result)
                    else:
                        _apply_terminal_eviction(metrics, local_result)
            elif global_policy is not None:
                global_result = global_policy.access(
                    event.page_id,
                    event.is_write,
                    event.timestamp,
                )
                _update_membership(global_membership, event.page_id, global_result)
                _apply_terminal_eviction(metrics, global_result)
            else:
                pass

        _emit_progress(metrics.requests, started, progress_every, progress_cb)

    policies = list(local_policies.values())
    if global_policy is not None:
        policies.append(global_policy)
    extra = _aggregate_policy_extra(policies)
    extra.update(
        {
            'scope': 'hybrid',
            'pid_count': len(pid_counts),
            'local_active_pids': len(local_policies),
            'local_total_pages': sum(quotas.values()),
            'global_total_pages': global_pool,
            'hybrid_local_ratio': hybrid_local_ratio,
        }
    )
    metrics.extra = extra
    return metrics


def _emit_progress(
    requests: int,
    started: float,
    progress_every: int,
    progress_cb: ProgressCallback | None,
) -> None:
    if (
        progress_cb is not None
        and progress_every > 0
        and requests % progress_every == 0
    ):
        progress_cb(requests, perf_counter() - started)


def _record_trace_event(metrics: SimulationMetrics, event: TraceEvent) -> None:
    if event.request_page_index == 0:
        metrics.trace_rows += 1
    metrics.requests += 1


def _compute_pid_quotas(pid_counts: dict[int, int], capacity: int) -> dict[int, int]:
    if capacity < 0:
        raise ValueError('capacity must be >= 0')
    if not pid_counts:
        return {}

    ranked = sorted(pid_counts, key=lambda p: (-pid_counts[p], p))
    quotas = {pid: 0 for pid in ranked}
    n = len(ranked)

    if capacity == 0:
        return quotas

    if capacity >= n:
        base, rem = divmod(capacity, n)
        for idx, pid in enumerate(ranked):
            quotas[pid] = base + (1 if idx < rem else 0)
        return quotas

    for pid in ranked[:capacity]:
        quotas[pid] = 1
    return quotas


def _apply_request_result(metrics: SimulationMetrics, result) -> None:
    if result.hit:
        metrics.hits += 1
        return

    metrics.misses += 1
    metrics.storage_reads += 1
    _apply_terminal_eviction(metrics, result)


def _apply_terminal_eviction(metrics: SimulationMetrics, result) -> None:
    if result.evicted_page_id is None:
        return
    if result.evicted_dirty:
        metrics.storage_writes += 1
        metrics.dirty_evictions += 1
    else:
        metrics.clean_evictions += 1


def _update_membership(membership: set[int], page_id: int, result) -> None:
    membership.add(page_id)
    if result.evicted_page_id is not None:
        membership.discard(result.evicted_page_id)


def _aggregate_policy_extra(policies: list[CachePolicy]) -> dict[str, float | int | str]:
    agg: dict[str, float | int | str] = {}
    numeric_acc: defaultdict[str, float] = defaultdict(float)

    for policy in policies:
        extra = policy.extra_metrics()
        for key, value in extra.items():
            if isinstance(value, (int, float)):
                numeric_acc[key] += float(value)
            else:
                agg[key] = value

    for key, value in numeric_acc.items():
        agg[key] = int(value) if float(value).is_integer() else float(value)

    misl = numeric_acc.get('mispredictions')
    lbl = numeric_acc.get('total_labeled_predictions')
    if misl is not None and lbl is not None:
        agg['loss'] = float(misl / lbl) if lbl > 0 else 0.0
    return agg
