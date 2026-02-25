from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterator

from .types import TraceEvent


def _parse_op(op_token: str) -> bool | None:
    """
    Return True for write, False for read, None if unrecognized.
    If both R and W appear, write takes precedence.
    """
    token = op_token.upper()
    has_w = "W" in token
    has_r = "R" in token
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
        raise ValueError("page_size must be > 0")
    if block_size <= 0:
        raise ValueError("block_size must be > 0")

    path = Path(trace_path)
    log = logger or logging.getLogger(__name__)
    with path.open("r", encoding="utf-8", errors="replace") as f:
        for line_no, raw_line in enumerate(f, start=1):
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith("#") or line.startswith("//"):
                continue

            parts = line.split()
            if len(parts) < 4:
                if verbose:
                    log.warning("Skipping malformed line %s:%d", path, line_no)
                continue

            try:
                timestamp = float(parts[0])
                op_token = parts[1]
                lba = int(parts[2])
                _size_blocks = int(parts[3])  # parsed for format validation
            except ValueError:
                if verbose:
                    log.warning("Skipping non-numeric line %s:%d", path, line_no)
                continue

            is_write = _parse_op(op_token)
            if is_write is None:
                if verbose:
                    log.warning(
                        "Skipping line with unrecognized op %s:%d op=%r",
                        path,
                        line_no,
                        op_token,
                    )
                continue

            page_id = (lba * block_size) // page_size
            yield TraceEvent(timestamp=timestamp, page_id=page_id, is_write=is_write)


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
