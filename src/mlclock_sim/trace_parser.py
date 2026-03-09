from __future__ import annotations

import logging
from collections import Counter
from pathlib import Path
from typing import Iterator

from .types import TraceEvent

ParsedRequest = tuple[float, bool, int, int, int]


def _parse_op(op_token: str) -> bool | None:
    """
    Return True for write, False for read, None if unrecognized.
    If both R and W appear, write takes precedence.
    """
    token = op_token.upper()
    has_w = 'W' in token
    has_r = 'R' in token
    if has_w:
        return True
    if has_r:
        return False
    return None


def iter_trace_events(
    trace_path: str | Path,
    *,
    block_size: int = 512,
    page_size: int = 4096,
    verbose: bool = False,
    logger: logging.Logger | None = None,
) -> Iterator[TraceEvent]:
    if page_size <= 0:
        raise ValueError('page_size must be > 0')
    if block_size <= 0:
        raise ValueError('block_size must be > 0')

    path = Path(trace_path)
    log = logger or logging.getLogger(__name__)
    with path.open('r', encoding='utf-8', errors='replace') as f:
        for line_no, raw_line in enumerate(f, start=1):
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith('#') or line.startswith('//'):
                continue

            parsed: ParsedRequest | None = None
            if ',' in line:
                csv_parts = [part.strip() for part in line.split(',')]
                parsed = _parse_cambridge_csv_line(csv_parts)
                if parsed is None:
                    parsed = _parse_spc_line(csv_parts, block_size=block_size)

            if parsed is None:
                parts = line.split()
                if len(parts) < 4:
                    if verbose:
                        log.warning('Skipping malformed line %s:%d', path, line_no)
                    continue
                parsed = _parse_revised_line(parts, block_size=block_size)
                if parsed is None:
                    parsed = _parse_blkparse_line(parts, block_size=block_size)

            if parsed is None:
                if verbose:
                    log.warning('Skipping unrecognized line format %s:%d', path, line_no)
                continue

            timestamp, is_write, start_byte, size_bytes, pid = parsed
            first_page, page_count = _page_span(start_byte, size_bytes, page_size)
            for page_offset in range(page_count):
                yield TraceEvent(
                    timestamp=timestamp,
                    page_id=first_page + page_offset,
                    is_write=is_write,
                    pid=pid,
                    trace_row=line_no,
                    request_page_index=page_offset,
                    request_page_count=page_count,
                )


def estimate_unique_pages(
    trace_path: str | Path,
    *,
    block_size: int = 512,
    page_size: int = 4096,
    verbose: bool = False,
) -> int:
    unique_pages: set[int] = set()
    for event in iter_trace_events(
        trace_path,
        block_size=block_size,
        page_size=page_size,
        verbose=verbose,
    ):
        unique_pages.add(event.page_id)
    return len(unique_pages)


def _page_span(start_byte: int, size_bytes: int, page_size: int) -> tuple[int, int]:
    if start_byte < 0 or size_bytes <= 0:
        raise ValueError('request span must be positive and non-negative')

    first_page = start_byte // page_size
    last_page = (start_byte + size_bytes - 1) // page_size
    return first_page, (last_page - first_page + 1)


def _parse_revised_line(
    parts: list[str],
    *,
    block_size: int,
) -> ParsedRequest | None:
    """
    Parse revised FIU format:
    <timestamp> <op> <lba> <size> ...
    """
    if len(parts) < 4:
        return None
    try:
        timestamp = float(parts[0])
        op_token = parts[1]
        lba = int(parts[2])
        size_blocks = int(parts[3])
    except ValueError:
        return None

    is_write = _parse_op(op_token)
    if is_write is None or lba < 0 or size_blocks <= 0:
        return None
    return (timestamp, is_write, lba * block_size, size_blocks * block_size, 0)


def _parse_blkparse_line(
    parts: list[str],
    *,
    block_size: int,
) -> ParsedRequest | None:
    """
    Parse FIU original blkparse-like format:
    <ts> <pid> <process> <lba> <size> <op> ...

    We normalize integer timestamps to seconds by assuming microseconds.
    """
    if len(parts) < 6:
        return None

    try:
        raw_ts = parts[0]
        timestamp = float(raw_ts)
        pid = int(parts[1])
        lba = int(parts[3])
        size_blocks = int(parts[4])
        op_token = parts[5]
    except ValueError:
        return None

    is_write = _parse_op(op_token)
    if is_write is None or lba < 0 or size_blocks <= 0:
        return None

    if '.' not in raw_ts and 'e' not in raw_ts.lower():
        timestamp /= 1_000_000.0

    return (timestamp, is_write, lba * block_size, size_blocks * block_size, pid)


def _parse_cambridge_csv_line(parts: list[str]) -> ParsedRequest | None:
    """
    Parse Cambridge/MSR CSV format:
    Timestamp,Hostname,DiskNumber,Type,Offset,Size,ResponseTime

    Timestamp and ResponseTime are in Windows filetime units (100ns).
    """
    if len(parts) < 7:
        return None

    if parts[0].lower() == 'timestamp' and parts[3].lower() == 'type':
        return None

    try:
        timestamp_raw = float(parts[0])
        op_token = parts[3]
        offset_bytes = int(parts[4])
        size_bytes = int(parts[5])
    except ValueError:
        return None

    is_write = _parse_op(op_token)
    if is_write is None:
        return None

    timestamp = timestamp_raw / 10_000_000.0

    if offset_bytes < 0 or size_bytes <= 0:
        return None

    return (timestamp, is_write, offset_bytes, size_bytes, 0)


def _parse_spc_line(
    parts: list[str],
    *,
    block_size: int,
) -> ParsedRequest | None:
    """
    Parse SPC trace format:
    ASU,LBA,Size,Opcode,Timestamp[,optional...]

    Field 1 (ASU) identifies the application-specific unit and is ignored by the
    current page-cache model. Field 2 is an LBA-like block offset, field 3 is
    the transfer size in bytes, and field 5 is a timestamp offset in seconds.
    """
    if len(parts) < 5:
        return None

    try:
        _asu = int(parts[0])
        lba = int(parts[1])
        size_bytes = int(parts[2])
        op_token = parts[3]
        timestamp = float(parts[4])
    except ValueError:
        return None

    is_write = _parse_op(op_token)
    if is_write is None or lba < 0 or size_bytes <= 0:
        return None

    return (timestamp, is_write, lba * block_size, size_bytes, 0)


def count_pid_requests(
    trace_path: str | Path,
    *,
    block_size: int = 512,
    page_size: int = 4096,
    verbose: bool = False,
) -> dict[int, int]:
    counter: Counter[int] = Counter()
    for event in iter_trace_events(
        trace_path,
        block_size=block_size,
        page_size=page_size,
        verbose=verbose,
    ):
        counter[event.pid] += 1
    return dict(counter)
