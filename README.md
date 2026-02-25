# ML-CLOCK Trace-Driven Page Cache Simulator (Python 3.10+)

Trace-driven simulator for evaluating:

- `FIFO`
- `LRU`
- `LFU` (recency tie-break)
- `CLOCK`
- `Sp.Clock`
- `ML-CLOCK` (Cho and Kang, Electronics 2021)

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
- `.trace`
- `.log`
- `.gz`
- `.blk`
- `.trc`
- `.dat`
- `.revised`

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
```

By default the runner prints live progress (`start`, periodic `progress`, `done`)
for each trace/algo/cache run.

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

## Output

- `out/results.csv`
- `out/plots/hit_ratio_vs_cache_size.png`
- `out/plots/storage_writes_vs_cache_size.png`
- `out/plots/mlclock_loss_vs_cache_size.png` (if ML-CLOCK selected)

## Tests

```bash
python -m pytest -q
```
