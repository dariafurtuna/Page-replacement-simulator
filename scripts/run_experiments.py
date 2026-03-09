#!/usr/bin/env python3
from __future__ import annotations

import argparse
import logging
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mlclock_sim.experiments import (  # noqa: E402
    collect_traces,
    parse_algo_list,
    parse_cache_size_spec,
    run_experiments,
    write_results_csv,
)
from mlclock_sim.plotting import (  # noqa: E402
    plot_hit_ratio,
    plot_mlclock_loss,
    plot_storage_writes,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Trace-driven page cache experiments for ML-CLOCK and baselines.",
    )
    parser.add_argument(
        "--trace",
        action="append",
        default=[],
        help="Path to one trace file (repeatable).",
    )
    parser.add_argument(
        "--trace-dir",
        default=None,
        help="Directory containing trace files.",
    )
    parser.add_argument(
        "--algos",
        default="fifo,lru,lfu,clock,spclock,mlclock",
        help="Comma-separated algorithm list.",
    )
    parser.add_argument(
        "--cache-sizes",
        required=True,
        help=(
            "Comma-separated cache sizes. Use integers (e.g., 1024,2048) or ratios in (0,1)"
            " (e.g., 0.001,0.005 of unique pages)."
        ),
    )
    parser.add_argument("--page-size", type=int, default=4096)
    parser.add_argument("--block-size", type=int, default=512)
    parser.add_argument("--out", required=True, help="Output directory.")
    parser.add_argument("--lr", type=float, default=0.01, help="ML-CLOCK learning rate.")
    parser.add_argument(
        "--scope",
        choices=["global", "local", "hybrid"],
        default="global",
        help="Cache sharing scope: global shared cache, per-process local, or hybrid.",
    )
    parser.add_argument(
        "--hybrid-local-ratio",
        type=float,
        default=0.5,
        help="For --scope hybrid: fraction of total cache reserved for local per-PID pools.",
    )
    parser.add_argument(
        "--progress-every",
        type=int,
        default=100000,
        help="Print live progress every N processed requests per run.",
    )
    parser.add_argument(
        "--no-progress",
        action="store_true",
        help="Disable live progress updates.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed (kept for reproducibility and future stochastic extensions).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose parser warnings/logging.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s: %(message)s",
    )
    random.seed(args.seed)

    try:
        trace_paths = collect_traces(traces=args.trace, trace_dir=args.trace_dir)
        algos = parse_algo_list(args.algos)
        cache_spec, ratio_mode = parse_cache_size_spec(args.cache_sizes)
        if args.progress_every <= 0:
            raise ValueError("--progress-every must be > 0")
        if not (0.0 <= args.hybrid_local_ratio <= 1.0):
            raise ValueError("--hybrid-local-ratio must be in [0,1]")
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    out_dir = Path(args.out)
    plots_dir = out_dir / "plots"
    out_dir.mkdir(parents=True, exist_ok=True)
    plots_dir.mkdir(parents=True, exist_ok=True)

    try:
        rows = run_experiments(
            trace_paths=trace_paths,
            algos=algos,
            cache_spec=cache_spec,
            ratio_mode=ratio_mode,
            page_size=args.page_size,
            block_size=args.block_size,
            lr=args.lr,
            verbose=args.verbose,
            progress=not args.no_progress,
            progress_every=args.progress_every,
            scope=args.scope,
            hybrid_local_ratio=args.hybrid_local_ratio,
        )
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        print(
            "Hint: put FIU traces in ./traces and pass --trace traces/<name>.txt "
            "or --trace-dir traces",
            file=sys.stderr,
        )
        return 2
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    results_csv = out_dir / "results.csv"
    write_results_csv(rows, results_csv)

    hit_plot = plot_hit_ratio(rows, plots_dir)
    write_plot = plot_storage_writes(rows, plots_dir)
    loss_plot = plot_mlclock_loss(rows, plots_dir)

    print(f"Wrote: {results_csv}")
    print(f"Wrote: {hit_plot}")
    print(f"Wrote: {write_plot}")
    if loss_plot is not None:
        print(f"Wrote: {loss_plot}")
    else:
        print("Skipped ML-CLOCK loss plot (no mlclock rows).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
