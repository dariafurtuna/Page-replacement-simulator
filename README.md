# ML-CLOCK Trace-Driven Page Cache Simulator (Python 3.10+)

Trace-driven simulator for evaluating:

- `FIFO`
- `LRU`
- `LFU` (recency tie-break)
- `CLOCK`
- `Sp.Clock`
- `ML-CLOCK` (Cho and Kang, Electronics 2021)

## Model boundary

This repository is a trace-driven replacement-policy simulator, not a full OS or
hardware emulator. The explicit modeling assumptions are documented in
[MODEL_ASSUMPTIONS.md](/home/daria/ML-CLOCK/MODEL_ASSUMPTIONS.md).
Workload summaries and characteristic tags are documented in
[WORKLOAD_CHARACTERISTICS.md](/home/daria/ML-CLOCK/WORKLOAD_CHARACTERISTICS.md).

Conceptually, the real system and this simulator relate like this:

```text
Real system
-----------
Application
  -> CPU executes user code
  -> system call (read/write)
  -> OS kernel
  -> page cache lookup
     -> hit: serve from RAM / mark page dirty
     -> miss: issue block I/O
  -> block layer / driver
  -> SSD or HDD

This project
------------
Trace row
  -> parse request fields
  -> expand the byte range into touched page_ids
  -> simulated page cache lookup per page
  -> replacement policy decision
  -> count hits, misses, storage_reads, storage_writes
```

So the simulator models the page-cache replacement decision over a trace-derived
request stream. It does not emulate the full OS, CPU scheduling, filesystem, or
device internals.

A single trace row may therefore become multiple page-level cache accesses when
the request spans more than one page. In run output and CSV results, `requests`
means page-level accesses, while `trace_rows` records the original number of
parseable trace rows.

## Important: trace files are not bundled

Large FIU traces are not stored in this repo. Put your own trace files under `traces/`.

Recommended layout:

```text
ML-CLOCK/
  traces/
    ikki.txt
    webmail.txt
    web-vm.txt
```

The runner accepts trace-like suffixes:

- `.txt`
- `.csv`
- `.trace`
- `.log`
- `.gz`
- `.blk`
- `.blkparse`
- `.trc`
- `.dat`
- `.revised`
- `.spc`

In `--trace-dir` mode, metadata files named `README.*`, `DISCLAIMER.*`, and
`MD5.*` are ignored automatically.

## Project structure

```text
.
├── requirements.txt
├── README.md
├── scripts/
│   └── run_experiments.py
├── src/
│   └── mlclock_sim/
├── tests/
│   └── data/
└── traces/
    └── README.md
```

## Install (recommended: virtual environment)

Ubuntu/WSL may block global `pip install` with the "externally-managed-environment"
error (PEP 668). Use a local virtual environment:

```bash
cd ~/ML-CLOCK
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If `python3 -m venv` fails, install the venv package once:

```bash
sudo apt update
sudo apt install -y python3-venv
```

## Run experiments

Single trace:

```bash
python scripts/run_experiments.py \
  --trace traces/ikki.txt \
  --algos fifo,lru,clock,mlclock \
  --cache-sizes 1024,2048 \
  --out out

python scripts/run_experiments.py \
  --trace traces/fiu_traces/casa-110108-112108.1.blkparse \
  --algos fifo,lru,clock,mlclock \
  --cache-sizes 1024,2048 \
  --out out

```

By default the runner prints live progress (`start`, periodic `progress`, `done`)
for each trace/algo/cache run.

Global vs local vs hybrid cache sharing (PID-aware for blkparse traces):

```bash
# Global shared cache (default)
python scripts/run_experiments.py \
  --trace traces/fiu_traces/casa-110108-112108.1.blkparse \
  --algos fifo,lru,lfu,clock,spclock,mlclock \
  --cache-sizes 1024,2048 \
  --scope global \
  --out out_global

# Strict local: per-PID isolated partitions
python scripts/run_experiments.py \
  --trace traces/fiu_traces/casa-110108-112108.1.blkparse \
  --algos fifo,lru,lfu,clock,spclock,mlclock \
  --cache-sizes 1024,2048 \
  --scope local \
  --out out_local

# Hybrid: local per-PID pool + shared global pool
python scripts/run_experiments.py \
  --trace traces/fiu_traces/casa-110108-112108.1.blkparse \
  --algos fifo,lru,lfu,clock,spclock,mlclock \
  --cache-sizes 1024,2048 \
  --scope hybrid \
  --hybrid-local-ratio 0.5 \
  --out out_hybrid
```

All traces in `traces/`:

```bash
python scripts/run_experiments.py \
  --trace-dir traces \
  --algos fifo,lru,lfu,clock,spclock,mlclock \
  --cache-sizes 1024,2048,4096 \
  --out out
```

Tune progress update frequency:

```bash
python scripts/run_experiments.py \
  --trace traces/ikki.txt \
  --algos fifo,lru,clock,mlclock \
  --cache-sizes 1024,2048 \
  --progress-every 50000 \
  --out out
```

Disable live progress:

```bash
python scripts/run_experiments.py \
  --trace traces/ikki.txt \
  --algos fifo,lru,clock,mlclock \
  --cache-sizes 1024,2048 \
  --no-progress \
  --out out
```

Ratio-based cache sizes (first pass estimates unique pages):

```bash
python scripts/run_experiments.py \
  --trace-dir traces \
  --algos fifo,lru,lfu,clock,spclock,mlclock \
  --cache-sizes 0.001,0.002,0.005 \
  --out out

python scripts/run_experiments.py \
  --trace traces/fiu_traces/casa-110108-112108.1.blkparse \
  --algos fifo,lru,lfu,clock,spclock,mlclock \
  --cache-sizes 0.001,0.002,0.003,0.004,0.005 \
  --out out_paper_like \
  --progress-every 200000
```

Verbose parser warnings:

```bash
python scripts/run_experiments.py \
  --trace traces/ikki.txt \
  --cache-sizes 1024 \
  --out out \
  --verbose
```

## FIU trace parsing behavior

Expected columns:

```text
<timestamp> <op> <lba> <size> <pattern> <v1> <v2> <v3>
```

Also supported (official FIU blkparse-like format):

```text
<timestamp_us> <pid> <process> <lba> <size> <op> ...
```

Also supported (Cambridge/MSR CSV format):

```text
Timestamp,Hostname,DiskNumber,Type,Offset,Size,ResponseTime
```

Rules:

- Empty lines are ignored.
- Lines starting with `#` or `//` are ignored.
- Whitespace can be spaces or tabs.
- `op` parsing:
  - contains `W` => WRITE
  - else contains `R` => READ
  - contains both => WRITE
  - contains neither => skip (warning only in `--verbose`)
- `page_id` mapping:
  - `page_id = (lba * block_size) // page_size`
  - default `block_size=512`, `page_size=4096`
- For blkparse integer timestamps, values are interpreted as microseconds and
  normalized to seconds.
- For Cambridge CSV traces:
  - `Type` is treated like `op` (`Read`/`Write`).
  - `Offset` (bytes) is converted to LBA using `block_size`.
  - `Timestamp` (Windows filetime 100ns units) is normalized to seconds.
- PID handling:
  - revised-format traces do not include PID and are treated as `pid=0`
  - blkparse traces include PID and can use `--scope local|hybrid`
  - Cambridge CSV traces do not include PID and are treated as `pid=0`

## Output

- `out/results.csv`
- `out/plots/hit_ratio_vs_cache_size.png`
- `out/plots/storage_writes_vs_cache_size.png`
- `out/plots/mlclock_loss_vs_cache_size.png` (if ML-CLOCK selected)

## Tests

```bash
python -m pytest -q
```
