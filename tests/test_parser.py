from __future__ import annotations

from pathlib import Path

from mlclock_sim.trace_parser import iter_trace_events


def test_parser_handles_comments_whitespace_and_op_detection() -> None:
    trace_path = Path(__file__).parent / 'data' / 'parser_mixed.trace'
    events = list(iter_trace_events(trace_path, block_size=512, page_size=4096, verbose=True))

    assert len(events) == 4

    assert events[0].is_write is True
    assert events[0].page_id == 0
    assert events[0].pid == 0
    assert events[0].request_page_count == 1

    assert events[1].is_write is False
    assert events[1].page_id == 1
    assert events[1].pid == 0

    assert events[2].is_write is True
    assert events[2].page_id == 2
    assert events[2].pid == 0

    assert events[3].is_write is False
    assert events[3].page_id == 4
    assert events[3].pid == 0


def test_parser_expands_revised_requests_across_all_touched_pages(tmp_path: Path) -> None:
    trace_path = tmp_path / 'expanded_revised.trace'
    trace_path.write_text('0.0 RS 4 16 seq 0 0 0\n', encoding='utf-8')

    events = list(iter_trace_events(trace_path, block_size=512, page_size=4096, verbose=True))

    assert [event.page_id for event in events] == [0, 1, 2]
    assert [event.request_page_index for event in events] == [0, 1, 2]
    assert [event.request_page_count for event in events] == [3, 3, 3]
    assert all(event.trace_row == 1 for event in events)


def test_parser_handles_fiu_blkparse_format() -> None:
    trace_path = Path(__file__).parent / 'data' / 'parser_blkparse.blkparse'
    events = list(iter_trace_events(trace_path, block_size=512, page_size=4096, verbose=True))

    assert len(events) == 2

    assert abs(events[0].timestamp - 0.467651) < 1e-9
    assert events[0].is_write is True
    assert events[0].page_id == (644661632 * 512) // 4096
    assert events[0].pid == 2522

    assert abs(events[1].timestamp - 0.467700) < 1e-9
    assert events[1].is_write is False
    assert events[1].page_id == events[0].page_id + 1
    assert events[1].pid == 100


def test_parser_expands_cambridge_requests_across_all_touched_pages(tmp_path: Path) -> None:
    trace_path = tmp_path / 'expanded_cambridge.csv'
    trace_path.write_text(
        'Timestamp,Hostname,DiskNumber,Type,Offset,Size,ResponseTime\n'
        '128166372003457260,prn,0,Read,2048,8192,1854\n',
        encoding='utf-8',
    )

    events = list(iter_trace_events(trace_path, block_size=512, page_size=4096, verbose=True))

    assert [event.page_id for event in events] == [0, 1, 2]
    assert [event.request_page_index for event in events] == [0, 1, 2]
    assert [event.request_page_count for event in events] == [3, 3, 3]
    assert all(event.trace_row == 2 for event in events)


def test_parser_handles_cambridge_csv_format() -> None:
    trace_path = Path(__file__).parent / 'data' / 'parser_cambridge.csv'
    events = list(iter_trace_events(trace_path, block_size=512, page_size=4096, verbose=True))

    assert len(events) == 2

    assert abs(events[0].timestamp - 12816637200.345726) < 1e-6
    assert events[0].is_write is True
    assert events[0].page_id == (3213955072 // 4096)
    assert events[0].pid == 0

    assert abs(events[1].timestamp - 12816637201.345726) < 1e-6
    assert events[1].is_write is False
    assert events[1].page_id == (3213959168 // 4096)
    assert events[1].pid == 0


def test_parser_handles_spc_format() -> None:
    trace_path = Path(__file__).parent / 'data' / 'parser_spc.spc'
    events = list(iter_trace_events(trace_path, block_size=512, page_size=4096, verbose=True))

    assert len(events) == 3

    assert abs(events[0].timestamp - 0.551706) < 1e-9
    assert events[0].is_write is True
    assert events[0].page_id == (20941264 * 512) // 4096
    assert events[0].pid == 0
    assert events[0].request_page_index == 0
    assert events[0].request_page_count == 2

    assert abs(events[1].timestamp - 0.551706) < 1e-9
    assert events[1].is_write is True
    assert events[1].page_id == events[0].page_id + 1
    assert events[1].request_page_index == 1
    assert events[1].request_page_count == 2

    assert abs(events[2].timestamp - 2.436645) < 1e-9
    assert events[2].is_write is False
    assert events[2].page_id == (10274472 * 512) // 4096
    assert events[2].pid == 0
    assert events[2].request_page_index == 0
    assert events[2].request_page_count == 1
