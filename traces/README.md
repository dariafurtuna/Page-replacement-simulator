# Trace Files Directory

Place FIU workload trace files in this folder.

Expected examples:

- `traces/ikki.txt`
- `traces/webmail.txt`
- `traces/web-vm.txt`

Run all traces in this folder:

```bash
python scripts/run_experiments.py --trace-dir traces --algos fifo,lru,lfu,clock,spclock,mlclock --cache-sizes 1024,2048 --out out
```

Notes:

- This repo does not ship FIU traces.
- Supported suffixes for `--trace-dir`: `.txt`, `.csv`, `.trace`, `.log`, `.gz`, `.blk`, `.blkparse`, `.trc`, `.dat`, `.revised`.
- Empty files are ignored automatically (useful for partial FIU downloads).
- Metadata files named `README.*`, `DISCLAIMER.*`, and `MD5.*` are ignored in `--trace-dir`.
- `.blkparse` traces include PID and support `--scope local` / `--scope hybrid`.
- Cambridge/MSR `.csv` traces are supported (timestamp, type, offset, size fields).
