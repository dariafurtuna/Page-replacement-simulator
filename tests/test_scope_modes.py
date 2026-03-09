from __future__ import annotations

from pathlib import Path

from mlclock_sim.simulator import simulate_trace


def test_local_scope_uses_pid_partitions() -> None:
    trace_path = Path(__file__).parent / 'data' / 'scope_blkparse.blkparse'
    metrics = simulate_trace(
        trace_path,
        algo='lru',
        capacity=2,
        scope='local',
        block_size=512,
        page_size=4096,
    )

    assert metrics.trace_rows == 6
    assert metrics.requests == 6
    assert metrics.extra['scope'] == 'local'
    assert metrics.extra['pid_count'] == 2
    assert metrics.extra['local_total_pages'] == 2
    assert metrics.extra['global_total_pages'] == 0


def test_hybrid_scope_reports_pool_sizes() -> None:
    trace_path = Path(__file__).parent / 'data' / 'scope_blkparse.blkparse'
    metrics = simulate_trace(
        trace_path,
        algo='clock',
        capacity=4,
        scope='hybrid',
        hybrid_local_ratio=0.5,
        block_size=512,
        page_size=4096,
    )

    assert metrics.trace_rows == 6
    assert metrics.requests == 6
    assert metrics.extra['scope'] == 'hybrid'
    assert metrics.extra['pid_count'] == 2
    assert metrics.extra['local_total_pages'] == 2
    assert metrics.extra['global_total_pages'] == 2
    assert metrics.extra['hybrid_local_ratio'] == 0.5
