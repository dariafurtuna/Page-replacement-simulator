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


def test_collect_traces_accepts_blkparse_suffix(tmp_path: Path) -> None:
    blk = tmp_path / "ikki1.blkparse"
    blk.write_text("467651 2522 kjournald 644661632 8 W 6 0 deadbeef\n", encoding="utf-8")

    traces = collect_traces(traces=None, trace_dir=str(tmp_path))
    names = {p.name for p in traces}
    assert "ikki1.blkparse" in names


def test_collect_traces_accepts_csv_suffix(tmp_path: Path) -> None:
    csv_trace = tmp_path / "prn_0.csv"
    csv_trace.write_text(
        "Timestamp,Hostname,DiskNumber,Type,Offset,Size,ResponseTime\n"
        "128166372003457260,prn,0,Write,3213955072,4096,1854\n",
        encoding="utf-8",
    )

    traces = collect_traces(traces=None, trace_dir=str(tmp_path))
    names = {p.name for p in traces}
    assert "prn_0.csv" in names


def test_collect_traces_ignores_empty_files(tmp_path: Path) -> None:
    empty_blk = tmp_path / "empty.blkparse"
    empty_blk.write_text("", encoding="utf-8")
    non_empty = tmp_path / "nonempty.blkparse"
    non_empty.write_text("467651 2522 kjournald 644661632 8 W 6 0 deadbeef\n", encoding="utf-8")

    traces = collect_traces(traces=None, trace_dir=str(tmp_path))
    names = {p.name for p in traces}
    assert "nonempty.blkparse" in names
    assert "empty.blkparse" not in names


def test_collect_traces_ignores_metadata_txt_files(tmp_path: Path) -> None:
    readme = tmp_path / "README.txt"
    readme.write_text("This is metadata, not a trace.\n", encoding="utf-8")
    trace = tmp_path / "ikki.txt"
    trace.write_text("0.0 WS 0 8 seq 0 0 0\n", encoding="utf-8")

    traces = collect_traces(traces=None, trace_dir=str(tmp_path))
    names = {p.name for p in traces}
    assert "ikki.txt" in names
    assert "README.txt" not in names



def test_collect_traces_accepts_spc_suffix(tmp_path: Path) -> None:
    spc_trace = tmp_path / "websearch2.spc"
    spc_trace.write_text(
        "0,20941264,8192,W,0.551706\n"
        "1,10274472,4096,R,2.436645\n",
        encoding="utf-8",
    )

    traces = collect_traces(traces=None, trace_dir=str(tmp_path))
    names = {p.name for p in traces}
    assert "websearch2.spc" in names
