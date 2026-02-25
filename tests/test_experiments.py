from __future__ import annotations

from pathlib import Path

from mlclock_sim.experiments import collect_traces


def test_collect_traces_accepts_revised_suffix(tmp_path: Path) -> None:
    revised = tmp_path / "ikki1.revised"
    revised.write_text("0.0 WS 0 8 seq 0 0 0\n", encoding="utf-8")

    traces = collect_traces(traces=None, trace_dir=str(tmp_path))
    assert len(traces) == 1
    assert traces[0].name == "ikki1.revised"


def test_collect_traces_ignores_zone_identifier_like_files(tmp_path: Path) -> None:
    valid = tmp_path / "ikki1.revised"
    valid.write_text("0.0 WS 0 8 seq 0 0 0\n", encoding="utf-8")

    sidecar = tmp_path / "ikki1.revisedZone.Identifier"
    sidecar.write_text("[ZoneTransfer]\nZoneId=3\n", encoding="utf-8")

    traces = collect_traces(traces=None, trace_dir=str(tmp_path))
    names = {p.name for p in traces}
    assert "ikki1.revised" in names
    assert "ikki1.revisedZone.Identifier" not in names
