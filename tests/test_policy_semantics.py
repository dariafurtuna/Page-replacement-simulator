from __future__ import annotations

from pathlib import Path

from mlclock_sim.policy_factory import create_policy
from mlclock_sim.policies.clock import ClockPolicy
from mlclock_sim.policies.fifo import FIFOPolicy
from mlclock_sim.policies.lru import LRUPolicy
from mlclock_sim.policies.mlclock import MLClockPolicy
from mlclock_sim.policies.spclock import SpClockPolicy
from mlclock_sim.simulator import simulate_trace


def test_create_policy_supports_documented_aliases() -> None:
    assert isinstance(create_policy("fifo", 1), FIFOPolicy)
    assert isinstance(create_policy("lru", 1), LRUPolicy)
    assert isinstance(create_policy("clock", 1), ClockPolicy)
    assert isinstance(create_policy("spclock", 1), SpClockPolicy)
    assert isinstance(create_policy("sp.clock", 1), SpClockPolicy)
    assert isinstance(create_policy("sp_clock", 1), SpClockPolicy)
    assert isinstance(create_policy("mlclock", 1), MLClockPolicy)
    assert isinstance(create_policy("ml-clock", 1), MLClockPolicy)
    assert isinstance(create_policy("ml_clock", 1), MLClockPolicy)


def test_fifo_hit_does_not_refresh_eviction_order() -> None:
    policy = FIFOPolicy(capacity=2)

    assert policy.access(1, False, 0.0).hit is False
    assert policy.access(2, False, 1.0).hit is False
    assert policy.access(1, True, 2.0).hit is True

    result = policy.access(3, False, 3.0)
    assert result.hit is False
    assert result.evicted_page_id == 1
    assert result.evicted_dirty is True


def test_lru_evicts_least_recently_used_page() -> None:
    policy = LRUPolicy(capacity=2)

    assert policy.access(1, False, 0.0).hit is False
    assert policy.access(2, False, 1.0).hit is False
    assert policy.access(1, False, 2.0).hit is True

    result = policy.access(3, False, 3.0)
    assert result.hit is False
    assert result.evicted_page_id == 2
    assert result.evicted_dirty is False


def test_clock_gives_second_chance_before_eviction() -> None:
    policy = ClockPolicy(capacity=2)
    policy.access(1, False, 0.0)
    policy.access(2, True, 1.0)

    policy._hand = 0
    policy._ring[0].ref_bit = 1
    policy._ring[1].ref_bit = 0

    result = policy.access(3, False, 2.0)
    assert result.hit is False
    assert result.evicted_page_id == 2
    assert result.evicted_dirty is True


def test_spclock_prefers_clean_eviction_when_available() -> None:
    policy = SpClockPolicy(capacity=2)
    policy.access(1, True, 0.0)
    policy.access(2, False, 1.0)

    result = policy.access(3, False, 2.0)
    assert result.hit is False
    assert result.evicted_page_id == 2
    assert result.evicted_dirty is False


def test_spclock_dirty_hand_preserves_next_candidate_on_insert() -> None:
    policy = SpClockPolicy(capacity=4)
    policy._dirty_ids = [10, 30]
    policy._dirty_hand_pos = 1

    policy._add_dirty_id(20)

    assert policy._dirty_ids == [10, 20, 30]
    assert policy._dirty_hand_pos == 2
    assert policy._dirty_ids[policy._dirty_hand_pos] == 30


def test_mlclock_dirty_hand_preserves_next_candidate_on_insert() -> None:
    policy = MLClockPolicy(capacity=4, lr=0.01)
    policy._dirty_ids = [10, 30]
    policy._d_hand_pos = 1

    policy._add_dirty_id(20)

    assert policy._dirty_ids == [10, 20, 30]
    assert policy._d_hand_pos == 2
    assert policy._dirty_ids[policy._d_hand_pos] == 30


def test_mlclock_predict_uses_current_ring_size_for_reuse_distance() -> None:
    policy = MLClockPolicy(capacity=8, lr=0.1, wd=-1.0, wc=0.0, wb=1.5)
    policy.access(1, False, 0.0)
    policy.access(2, False, 1.0)

    prediction = policy._predict(ref_count=1, last_access_ts=0.0, now_ts=4.0)
    assert len(policy) == 2
    assert prediction == 0


def test_mlclock_learn_uses_current_ring_size_for_weight_update() -> None:
    policy = MLClockPolicy(capacity=8, lr=0.1, wd=-1.0, wc=0.0, wb=1.5)
    policy.access(1, False, 0.0)
    policy.access(2, False, 1.0)

    policy._learn(ref_count=1, last_access_ts=0.0, now_ts=4.0, vexpect=1)

    assert abs(policy.wd - (-0.8)) < 1e-9
    assert abs(policy.wc - 0.1) < 1e-9
    assert abs(policy.wb - 1.6) < 1e-9


def test_mlclock_preference_table_evicts_dirty_candidate_only_for_c1_d0() -> None:
    policy = MLClockPolicy(capacity=2, lr=0.01)
    policy.access(10, False, 0.0)
    policy.access(20, True, 1.0)

    policy._ring[0].ref_count = 1
    policy._ring[1].ref_count = 99
    policy._predict = lambda ref_count, last_access_ts, now_ts: 1 if ref_count == 1 else 0

    victim_idx = policy._choose_victim_idx(0, 1, 2.0)
    assert victim_idx == 1


def test_mlclock_non_evicted_dirty_candidate_gets_second_chance() -> None:
    policy = MLClockPolicy(capacity=2, lr=0.01)
    policy.access(10, False, 0.0)
    policy.access(20, True, 1.0)

    policy._ring[1].ref_bit = 0
    policy._predict = lambda ref_count, last_access_ts, now_ts: 1 if ref_count == policy._ring[1].ref_count else 0

    victim_idx = policy._choose_victim_idx(0, 1, 2.0)
    assert victim_idx == 0
    assert policy._ring[1].ref_bit == 1


def test_mlclock_ghost_hit_retrains_and_replaces_ghost_entry() -> None:
    policy = MLClockPolicy(capacity=1, lr=0.1)
    policy.access(1, True, 0.0)
    policy.access(2, False, 1.0)

    assert policy.ghost_size == 1
    assert 1 in policy._ghost_map

    policy.access(1, False, 2.0)

    assert 1 not in policy._ghost_map
    assert policy.ghost_size == 1
    assert 2 in policy._ghost_map
    assert policy.total_labeled_predictions >= 1


def test_spclock_global_simulation_prefers_clean_eviction_in_metrics(tmp_path: Path) -> None:
    trace_path = tmp_path / "spclock_clean_preference.trace"
    trace_path.write_text(
        "0.0 W 0 8\n"
        "1.0 R 8 8\n"
        "2.0 R 16 8\n",
        encoding="utf-8",
    )

    metrics = simulate_trace(
        trace_path,
        algo="spclock",
        capacity=2,
        block_size=512,
        page_size=4096,
    )

    assert metrics.trace_rows == 3
    assert metrics.requests == 3
    assert metrics.misses == 3
    assert metrics.hits == 0
    assert metrics.storage_reads == 3
    assert metrics.storage_writes == 0
    assert metrics.clean_evictions == 1
    assert metrics.dirty_evictions == 0
