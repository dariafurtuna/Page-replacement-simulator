from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Iterable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _trace_algo_groups(
    rows: Iterable[dict],
    *,
    metric: str,
    algo_filter: set[str] | None = None,
) -> dict[str, dict[str, list[tuple[int, float]]]]:
    grouped: dict[str, dict[str, list[tuple[int, float]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for row in rows:
        algo = str(row["algo"]).lower()
        if algo_filter is not None and algo not in algo_filter:
            continue
        trace = str(row["trace"])
        cache_size = int(row["cache_size"])
        value = float(row.get(metric, 0.0))
        grouped[trace][algo].append((cache_size, value))

    for trace in grouped:
        for algo in grouped[trace]:
            grouped[trace][algo].sort(key=lambda x: x[0])
    return grouped


def _new_figure(n_traces: int) -> tuple[plt.Figure, list[plt.Axes]]:
    fig, axes = plt.subplots(
        nrows=n_traces,
        ncols=1,
        figsize=(8, max(3.2, 3.4 * n_traces)),
        squeeze=False,
    )
    return fig, [ax for row in axes for ax in row]


def plot_hit_ratio(rows: list[dict], out_dir: str | Path) -> Path:
    grouped = _trace_algo_groups(rows, metric="hit_ratio")
    traces = sorted(grouped)
    if not traces:
        raise ValueError("No rows to plot")

    fig, axes = _new_figure(len(traces))
    for ax, trace in zip(axes, traces):
        for algo, points in sorted(grouped[trace].items()):
            x = [p[0] for p in points]
            y = [p[1] for p in points]
            ax.plot(x, y, marker="o", label=algo)
        ax.set_title(f"{trace}: hit ratio vs cache size")
        ax.set_xlabel("cache size (pages)")
        ax.set_ylabel("hit ratio")
        ax.grid(alpha=0.3)
        ax.legend()

    fig.tight_layout()
    out_path = Path(out_dir) / "hit_ratio_vs_cache_size.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_storage_writes(rows: list[dict], out_dir: str | Path) -> Path:
    grouped = _trace_algo_groups(rows, metric="storage_writes")
    traces = sorted(grouped)
    if not traces:
        raise ValueError("No rows to plot")

    fig, axes = _new_figure(len(traces))
    for ax, trace in zip(axes, traces):
        for algo, points in sorted(grouped[trace].items()):
            x = [p[0] for p in points]
            y = [p[1] for p in points]
            ax.plot(x, y, marker="o", label=algo)
        ax.set_title(f"{trace}: storage writes vs cache size")
        ax.set_xlabel("cache size (pages)")
        ax.set_ylabel("storage writes")
        ax.grid(alpha=0.3)
        ax.legend()

    fig.tight_layout()
    out_path = Path(out_dir) / "storage_writes_vs_cache_size.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_mlclock_loss(rows: list[dict], out_dir: str | Path) -> Path | None:
    grouped = _trace_algo_groups(rows, metric="loss", algo_filter={"mlclock"})
    traces = sorted(grouped)
    if not traces:
        return None

    fig, axes = _new_figure(len(traces))
    for ax, trace in zip(axes, traces):
        points = grouped[trace].get("mlclock", [])
        if not points:
            continue
        x = [p[0] for p in points]
        y = [p[1] for p in points]
        ax.plot(x, y, marker="o", label="mlclock")
        ax.set_title(f"{trace}: ML-CLOCK loss vs cache size")
        ax.set_xlabel("cache size (pages)")
        ax.set_ylabel("loss (mispredictions / labeled predictions)")
        ax.grid(alpha=0.3)
        ax.legend()

    fig.tight_layout()
    out_path = Path(out_dir) / "mlclock_loss_vs_cache_size.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path
