from __future__ import annotations

from pathlib import Path

from mlclock_sim.policy_factory import create_policy
from mlclock_sim.policies.lfu import LFUPolicy
from mlclock_sim.policies.mlclock import MLClockPolicy
from mlclock_sim.simulator import simulate_trace


def test_fifo_metrics_on_simple_trace() -> None:
    trace_path = Path(__file__).parent / 'data' / 'simple.trace'
    metrics = simulate_trace(
        trace_path,
        algo='fifo',
        capacity=1,
        block_size=512,
        page_size=4096,
    )

    assert metrics.trace_rows == 3
    assert metrics.requests == 3
    assert metrics.hits == 1
    assert metrics.misses == 2
    assert metrics.storage_reads == 2
    assert metrics.storage_writes == 1
    assert metrics.dirty_evictions == 1
    assert metrics.clean_evictions == 0


def test_multi_page_requests_expand_into_page_level_accesses(tmp_path: Path) -> None:
    trace_path = tmp_path / 'expanded_simple.trace'
    trace_path.write_text(
        '0.0 RS 0 16 seq 0 0 0\n'
        '1.0 RS 8 8 seq 0 0 0\n',
        encoding='utf-8',
    )

    metrics = simulate_trace(
        trace_path,
        algo='fifo',
        capacity=1,
        block_size=512,
        page_size=4096,
    )

    assert metrics.trace_rows == 2
    assert metrics.requests == 3
    assert metrics.hits == 1
    assert metrics.misses == 2
    assert metrics.storage_reads == 2
    assert metrics.storage_writes == 0
    assert metrics.clean_evictions == 1
    assert metrics.dirty_evictions == 0


def test_all_policies_cache_never_exceeds_capacity() -> None:
    algos = ['fifo', 'lru', 'lfu', 'clock', 'spclock', 'mlclock']
    access_pattern = [
        (0, True, 0.0),
        (1, False, 1.0),
        (2, True, 2.0),
        (0, False, 3.0),
        (3, True, 4.0),
        (4, False, 5.0),
        (2, True, 6.0),
        (5, True, 7.0),
    ]

    for algo in algos:
        policy = create_policy(algo, capacity=3, lr=0.05)
        for page_id, is_write, ts in access_pattern:
            policy.access(page_id, is_write, ts)
            assert len(policy) <= 3
            if isinstance(policy, MLClockPolicy):
                assert policy.ghost_size <= 3
                dirty_ids = list(policy.dirty_ids)
                assert dirty_ids == sorted(dirty_ids)


def _is_cyclic_increasing(sequence: list[int]) -> bool:
    if len(sequence) <= 1:
        return True
    wraps = 0
    for i in range(1, len(sequence)):
        if sequence[i] < sequence[i - 1]:
            wraps += 1
            if wraps > 1:
                return False
    return True


def test_mlclock_d_hand_scans_dirty_pages_in_increasing_order() -> None:
    policy = MLClockPolicy(capacity=3, lr=0.01)

    policy.access(5, True, 0.0)
    policy.access(20, True, 1.0)
    policy.access(100, True, 2.0)

    policy.access(200, True, 3.0)
    scan = policy.debug_last_dirty_scan

    assert scan, 'expected D-hand dirty scan history'
    assert _is_cyclic_increasing(scan)


def test_lfu_evicts_lowest_frequency_first() -> None:
    policy = LFUPolicy(capacity=2)

    assert policy.access(1, False, 0.0).hit is False
    assert policy.access(2, False, 1.0).hit is False

    assert policy.access(1, False, 2.0).hit is True

    result = policy.access(3, False, 3.0)
    assert result.hit is False
    assert result.evicted_page_id == 2
    assert result.evicted_dirty is False


def test_lfu_tie_breaks_by_oldest_last_touch() -> None:
    policy = LFUPolicy(capacity=2)

    assert policy.access(10, True, 0.0).hit is False
    assert policy.access(20, False, 1.0).hit is False

    result = policy.access(30, False, 2.0)
    assert result.hit is False
    assert result.evicted_page_id == 10
    assert result.evicted_dirty is True
