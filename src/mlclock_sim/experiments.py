from __future__ import annotations

import csv
from time import perf_counter
from pathlib import Path
from typing import Iterable

from .simulator import simulate_trace
from .trace_parser import estimate_unique_pages

DEFAULT_ALGOS = ["fifo", "lru", "lfu", "clock", "spclock", "mlclock"]
TRACE_SUFFIXES = {
    ".txt",
    ".csv",
    ".trace",
    ".log",
    ".gz",
    ".blk",
    ".blkparse",
    ".trc",
    ".dat",
    ".revised",
    ".spc",
    "",
}


def _is_trace_candidate(path: Path) -> bool:
    if not path.is_file():
        return False
    if path.name.startswith("."):
        return False
    if path.stem.lower() in {"readme", "disclaimer", "md5"}:
        return False
    try:
        if path.stat().st_size == 0:
            return False
    except OSError:
        return False
    return path.suffix.lower() in TRACE_SUFFIXES


def collect_traces(
    *,
    traces: Iterable[str] | None,
    trace_dir: str | None,
) -> list[Path]:
    paths: list[Path] = []
    missing: list[Path] = []

    if traces:
        for p in traces:
            candidate = Path(p)
            if candidate.is_file():
                paths.append(candidate)
            else:
                missing.append(candidate)

    if trace_dir:
        d = Path(trace_dir)
        if not d.exists():
            raise ValueError(
                f"Trace directory does not exist: {d}. "
                "Create it and place FIU traces there, e.g. traces/ikki.txt."
            )
        if not d.is_dir():
            raise ValueError(f"Trace path is not a directory: {d}")
        paths.extend(sorted(p for p in d.iterdir() if _is_trace_candidate(p)))

    unique = sorted({p.resolve() for p in paths})
    if missing:
        missing_text = ", ".join(str(p) for p in missing)
        raise ValueError(
            f"Missing trace file(s): {missing_text}. "
            "Use an existing file path or put traces under ./traces."
        )
    if not unique:
        raise ValueError(
            "No trace files found. Use --trace and/or --trace-dir. "
            "Expected file suffixes: .txt, .csv, .trace, .log, .gz, .blk, .blkparse, "
            ".trc, .dat, .revised, .spc."
        )
    return unique


def parse_algo_list(spec: str | None) -> list[str]:
    if not spec:
        return DEFAULT_ALGOS.copy()
    algos = [a.strip().lower() for a in spec.split(",") if a.strip()]
    if not algos:
        raise ValueError("No valid algorithms provided.")
    return algos


def parse_cache_size_spec(spec: str) -> tuple[list[int] | list[float], bool]:
    tokens = [t.strip() for t in spec.split(",") if t.strip()]
    if not tokens:
        raise ValueError("cache size list is empty")

    parsed_float = [float(t) for t in tokens]
    ratio_mode = any(v < 1.0 for v in parsed_float)
    if ratio_mode:
        for value in parsed_float:
            if value <= 0 or value >= 1:
                raise ValueError(
                    "ratio cache sizes must be in (0,1), e.g. 0.001,0.005"
                )
        return parsed_float, True

    parsed_int: list[int] = []
    for value in parsed_float:
        if value <= 0 or int(value) != value:
            raise ValueError("explicit cache sizes must be positive integers")
        parsed_int.append(int(value))
    return parsed_int, False


def resolve_cache_sizes_for_trace(
    trace_path: Path,
    cache_spec: list[int] | list[float],
    *,
    ratio_mode: bool,
    block_size: int,
    page_size: int,
    verbose: bool = False,
) -> tuple[list[int], int | None]:
    if not ratio_mode:
        return [int(v) for v in cache_spec], None

    unique_pages = estimate_unique_pages(
        trace_path,
        block_size=block_size,
        page_size=page_size,
        verbose=verbose,
    )
    if unique_pages <= 0:
        raise ValueError(f"Trace has zero parseable requests: {trace_path}")

    capacities = [max(1, int(unique_pages * float(r))) for r in cache_spec]
    capacities = sorted(set(capacities))
    return capacities, unique_pages


def write_results_csv(rows: list[dict], out_csv: str | Path) -> None:
    if not rows:
        raise ValueError("No rows to write")

    keys: list[str] = []
    seen: set[str] = set()
    for row in rows:
        for key in row.keys():
            if key not in seen:
                seen.add(key)
                keys.append(key)

    out_path = Path(out_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def run_experiments(
    *,
    trace_paths: list[Path],
    algos: list[str],
    cache_spec: list[int] | list[float],
    ratio_mode: bool,
    page_size: int,
    block_size: int,
    lr: float,
    verbose: bool = False,
    progress: bool = True,
    progress_every: int = 100_000,
    scope: str = "global",
    hybrid_local_ratio: float = 0.5,
) -> list[dict]:
    if progress_every <= 0:
        raise ValueError("progress_every must be > 0")

    rows: list[dict] = []
    for trace_path in trace_paths:
        capacities, unique_pages = resolve_cache_sizes_for_trace(
            trace_path,
            cache_spec,
            ratio_mode=ratio_mode,
            block_size=block_size,
            page_size=page_size,
            verbose=verbose,
        )
        ratio_lookup: dict[int, float] = {}
        if ratio_mode and unique_pages:
            ratio_lookup = {c: c / unique_pages for c in capacities}

        for algo in algos:
            for capacity in capacities:
                run_tag = (
                    f"trace={trace_path.name} algo={algo} cache={capacity} scope={scope}"
                )
                if progress:
                    print(f"[RUN] start {run_tag}", flush=True)
                run_start = perf_counter()

                def _on_progress(requests: int, elapsed_s: float) -> None:
                    print(
                        f"[RUN] progress {run_tag} page_requests={requests:,} "
                        f"elapsed={elapsed_s:.1f}s",
                        flush=True,
                    )

                metrics = simulate_trace(
                    trace_path,
                    algo=algo,
                    capacity=capacity,
                    page_size=page_size,
                    block_size=block_size,
                    lr=lr,
                    verbose=verbose,
                    progress_every=progress_every if progress else 0,
                    progress_cb=_on_progress if progress else None,
                    scope=scope,
                    hybrid_local_ratio=hybrid_local_ratio,
                )
                elapsed = perf_counter() - run_start
                if progress:
                    print(
                        f"[RUN] done {run_tag} trace_rows={metrics.trace_rows:,} "
                        f"page_requests={metrics.requests:,} elapsed={elapsed:.1f}s "
                        f"hit_ratio={metrics.hit_ratio:.4f}",
                        flush=True,
                    )
                row = {
                    "trace": trace_path.name,
                    "trace_path": str(trace_path),
                    "algo": algo,
                    "scope": scope,
                    "cache_size": capacity,
                    "cache_ratio_of_unique_pages": ratio_lookup.get(capacity, ""),
                    "unique_pages": unique_pages if unique_pages is not None else "",
                }
                row.update(metrics.to_row())
                rows.append(row)
    return rows
