from __future__ import annotations

from pathlib import Path

from mlclock_sim.trace_parser import iter_trace_events


def test_parser_handles_comments_whitespace_and_op_detection() -> None:
    trace_path = Path(__file__).parent / "data" / "parser_mixed.trace"
    events = list(iter_trace_events(trace_path, block_size=512, page_size=4096, verbose=True))

    # Expect parsed lines: WS, rs, Wr, R (XX and badline skipped)
    assert len(events) == 4

    assert events[0].is_write is True
    assert events[0].page_id == 0  # lba 0

    assert events[1].is_write is False
    assert events[1].page_id == 1  # lba 8 -> page 1

    # "Wr" contains both W and R => WRITE wins.
    assert events[2].is_write is True
    assert events[2].page_id == 2

    assert events[3].is_write is False
    assert events[3].page_id == 4
