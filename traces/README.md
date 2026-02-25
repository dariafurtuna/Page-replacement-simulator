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
- Supported suffixes for `--trace-dir`: `.txt`, `.trace`, `.log`, `.gz`, `.blk`, `.trc`, `.dat`, `.revised`.
