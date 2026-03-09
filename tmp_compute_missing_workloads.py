from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import Counter
from pathlib import Path
import re

BLOCK_SIZE = 512
PAGE_SIZE = 4096
ROOT = Path("traces")
OUT = Path("tmp_missing_workloads.tsv")
META = {"README.md", "README.txt", "DISCLAIMER.txt", "MD5.txt", ".gitkeep"}


def documented_labels() -> set[str]:
    text = Path("WORKLOAD_CHARACTERISTICS.md").read_text(encoding="utf-8")
    return set(re.findall(r"\| `([^`]+)` \|", text))


def label_for_path(path: Path) -> str:
    rel = path.relative_to(ROOT).as_posix()
    if rel.startswith("small_ikki/"):
        return "small ikki"
    if rel.startswith("small_webmail/"):
        return "small webmail"
    if rel.startswith("small_webmail+online/"):
        return "small webmail+online"
    if path.suffix.lower() == ".csv":
        return path.stem
    return path.name


def iter_missing_items() -> list[tuple[int, str, str]]:
    documented = documented_labels()
    seen: set[str] = set()
    items: list[tuple[int, str, str]] = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.name in META or "Zone.Identifier" in path.name:
            continue
        label = label_for_path(path)
        if label in documented or label in seen:
            continue
        seen.add(label)
        items.append((path.stat().st_size, label, path.relative_to(ROOT).as_posix()))
    items.sort()
    return items


def load_completed() -> set[str]:
    if not OUT.exists():
        return set()
    done = set()
    for line in OUT.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        done.add(line.split("\t", 1)[0])
    return done


def parse_request(line: str) -> tuple[bool, int, int] | None:
    line = line.strip()
    if not line or line.startswith("#") or line.startswith("//"):
        return None

    if "," in line:
        parts = [part.strip() for part in line.split(",")]
        if len(parts) >= 7 and parts[0].lower() == "timestamp" and parts[3].lower() == "type":
            return None

        if len(parts) >= 5:
            try:
                int(parts[0])
                lba = int(parts[1])
                size_bytes = int(parts[2])
                op_token = parts[3]
                float(parts[4])
            except ValueError:
                pass
            else:
                if lba < 0 or size_bytes <= 0:
                    return None
                token = op_token.upper()
                if "W" in token:
                    return True, lba * BLOCK_SIZE, size_bytes
                if "R" in token:
                    return False, lba * BLOCK_SIZE, size_bytes
                return None

        if len(parts) >= 7:
            try:
                float(parts[0])
                op_token = parts[3]
                offset_bytes = int(parts[4])
                size_bytes = int(parts[5])
            except ValueError:
                return None
            if offset_bytes < 0 or size_bytes <= 0:
                return None
            token = op_token.upper()
            if "W" in token:
                return True, offset_bytes, size_bytes
            if "R" in token:
                return False, offset_bytes, size_bytes
            return None
        return None

    parts = line.split()
    if len(parts) >= 4:
        try:
            float(parts[0])
            op_token = parts[1]
            lba = int(parts[2])
            size_blocks = int(parts[3])
        except ValueError:
            pass
        else:
            if lba < 0 or size_blocks <= 0:
                return None
            token = op_token.upper()
            if "W" in token:
                return True, lba * BLOCK_SIZE, size_blocks * BLOCK_SIZE
            if "R" in token:
                return False, lba * BLOCK_SIZE, size_blocks * BLOCK_SIZE
            return None

    if len(parts) >= 6:
        try:
            float(parts[0])
            int(parts[1])
            lba = int(parts[3])
            size_blocks = int(parts[4])
            op_token = parts[5]
        except ValueError:
            return None
        if lba < 0 or size_blocks <= 0:
            return None
        token = op_token.upper()
        if "W" in token:
            return True, lba * BLOCK_SIZE, size_blocks * BLOCK_SIZE
        if "R" in token:
            return False, lba * BLOCK_SIZE, size_blocks * BLOCK_SIZE
        return None

    return None


def family_desc(label: str) -> tuple[str, str]:
    if label.startswith("casa-") and label.endswith(".blkparse"):
        disk = label.split("-")[-1].split(".")[0]
        return "FIU blkparse", f"Single host-volume block trace (`casa`, disk {disk}), PID-aware"
    match = re.match(r"([a-z]+\d*)_(\d+)$", label)
    if match:
        family, disk = match.groups()
        desc = f"Enterprise volume trace `{family}`, disk {disk}"
        if family == "web":
            desc += ", web-facing server family"
        elif family == "prxy":
            desc += ", proxy-facing server family"
        return "Cambridge/MSR CSV", desc
    return "Unknown", label


def matrix_note(label: str, request_count: int, read_pct: float, write_pct: float, reuse_pct: float, rpu: float, mode_bytes: int) -> str:
    if request_count == 0:
        return "Empty trace file; no parseable requests"
    if label.startswith("casa-") and label.endswith(".blkparse"):
        if write_pct >= 90:
            return "Extremely write-heavy; PID-aware blkparse trace"
        if write_pct >= 70:
            return "Write-heavy; PID-aware blkparse trace"
        return "PID-aware blkparse trace"

    tone = (
        "Read-heavy"
        if read_pct >= 70
        else "Extremely write-heavy"
        if write_pct >= 90
        else "Write-heavy"
        if write_pct >= 70
        else "Mixed-I/O"
    )
    parts = [tone]
    if reuse_pct >= 90:
        parts.append("with strong reuse")
    elif rpu < 5:
        parts.append("with a wide footprint")

    if mode_bytes == 512:
        parts.append("512 B requests dominate")
    elif mode_bytes == 1024:
        parts.append("1 KB requests dominate")
    elif mode_bytes == 8192:
        parts.append("8 KB requests dominate")
    elif mode_bytes == 65536:
        parts.append("64 KB requests dominate")
    elif mode_bytes not in {0, 4096}:
        parts.append(f"{mode_bytes} B requests dominate")

    return "; ".join(parts)


def compute_file(rel: str, label: str) -> str:
    path = ROOT / rel
    source_family, conceptual = family_desc(label)
    request_count = 0
    read_count = 0
    write_count = 0
    total_size = 0
    size_counter: Counter[int] = Counter()
    starts: list[int] = []
    ends: list[int] = []
    unique_pages = 0
    reused_requests = 0

    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            parsed = parse_request(raw)
            if parsed is None:
                continue
            is_write, start_byte, size_bytes = parsed
            start_page = start_byte // PAGE_SIZE
            end_page = (start_byte + size_bytes - 1) // PAGE_SIZE

            if starts:
                left = bisect_left(ends, start_page - 1)
                right = bisect_right(starts, end_page + 1)
            else:
                left = right = 0

            overlap = 0
            if left < right:
                for seen_start, seen_end in zip(starts[left:right], ends[left:right]):
                    lo = max(start_page, seen_start)
                    hi = min(end_page, seen_end)
                    if lo <= hi:
                        overlap += hi - lo + 1
                if overlap > 0:
                    reused_requests += 1
                starts[left:right] = [min(start_page, starts[left])]
                ends[left:right] = [max(end_page, ends[right - 1])]
            else:
                starts[left:left] = [start_page]
                ends[left:left] = [end_page]

            unique_pages += (end_page - start_page + 1) - overlap
            request_count += 1
            read_count += int(not is_write)
            write_count += int(is_write)
            total_size += size_bytes
            size_counter[size_bytes] += 1

    if request_count == 0:
        rpu = 0.0
        read_pct = 0.0
        write_pct = 0.0
        avg_bytes = 0
        mode_bytes = 0
        reuse_pct = 0.0
    else:
        rpu = request_count / unique_pages if unique_pages else 0.0
        read_pct = read_count * 100.0 / request_count
        write_pct = write_count * 100.0 / request_count
        avg_bytes = round(total_size / request_count)
        mode_bytes = size_counter.most_common(1)[0][0]
        reuse_pct = reused_requests * 100.0 / request_count

    note = matrix_note(label, request_count, read_pct, write_pct, reuse_pct, rpu, mode_bytes)
    read_heavy = "Y" if read_pct >= 70 else "-"
    write_heavy = "Y" if write_pct >= 70 else "-"
    high_reuse = "Y" if reuse_pct >= 90 else "-"
    wide = "Y" if request_count > 0 and rpu < 5 else "-"
    four_k = "Y" if mode_bytes == 4096 else "-"

    return "\t".join([
        label,
        rel,
        source_family,
        conceptual,
        "1",
        f"{request_count:,}",
        f"{unique_pages:,}",
        f"{rpu:.2f}",
        f"{read_pct:.2f}%",
        f"{write_pct:.2f}%",
        f"{avg_bytes:,}",
        f"{mode_bytes:,}",
        f"{reuse_pct:.2f}%",
        read_heavy,
        write_heavy,
        high_reuse,
        wide,
        four_k,
        "-",
        note,
    ])


def main() -> None:
    completed = load_completed()
    with OUT.open("a", encoding="utf-8") as out:
        for _size, label, rel in iter_missing_items():
            if label in completed:
                continue
            out.write(compute_file(rel, label) + "\n")
            out.flush()
            print(f"done\t{label}")


if __name__ == "__main__":
    main()
