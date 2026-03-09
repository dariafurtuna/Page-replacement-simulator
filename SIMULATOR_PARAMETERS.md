# Simulator Parameters

This file lists the parameters that can currently be varied in the ML-CLOCK simulator.

## Tunable Parameters

| Parameter | How to set it | Allowed values / examples | Default | Applies to | Effect on experiments |
|---|---|---|---|---|---|
| Trace file(s) | `--trace` | repeatable file paths | none | all runs | Chooses the workload(s) to simulate |
| Trace directory | `--trace-dir` | directory path | none | all runs | Runs all detected trace files in a directory |
| Algorithm list | `--algos` | `fifo,lru,lfu,clock,spclock,mlclock` | `fifo,lru,lfu,clock,spclock,mlclock` | all runs | Chooses which policies are compared |
| Cache sizes | `--cache-sizes` | integers like `1024,2048` or ratios like `0.001,0.005` | required | all runs | Sets cache capacity in pages or as a ratio of unique pages |
| Page size | `--page-size` | positive integer bytes, e.g. `4096`, `8192` | `4096` | parser + simulator | Controls page mapping and multi-page request expansion |
| Block size | `--block-size` | positive integer bytes, e.g. `512`, `4096` | `512` | parser + simulator | Controls LBA/offset interpretation before page mapping |
| ML-CLOCK learning rate | `--lr` | positive float, e.g. `0.01`, `0.05` | `0.01` | ML-CLOCK only | Changes how aggressively perceptron weights update |
| Cache sharing scope | `--scope` | `global`, `local`, `hybrid` | `global` | all policies | Chooses shared cache vs per-PID partitions vs mixed mode |
| Hybrid local ratio | `--hybrid-local-ratio` | float in `[0,1]`, e.g. `0.5` | `0.5` | `hybrid` scope only | Splits total cache between per-PID local pools and shared global pool |
| Progress interval | `--progress-every` | positive integer, e.g. `50000`, `100000` | `100000` | runner only | Controls how often progress is printed |
| Progress on/off | `--no-progress` | flag | off | runner only | Disables live progress output |
| Verbose parser logging | `--verbose` | flag | off | parser + runner | Enables parser warnings and more logging |
| Random seed | `--seed` | integer | `42` | runner only | Reserved for reproducibility; current simulator is effectively deterministic |

## Code-Only Parameters

| Parameter | Location | Default | Notes |
|---|---|---|---|
| ML-CLOCK `wd` | `src/mlclock_sim/policies/mlclock.py` | `-1.0` | Initial weight for reuse-distance input |
| ML-CLOCK `wc` | `src/mlclock_sim/policies/mlclock.py` | `1.5` | Initial weight for reference-count input |
| ML-CLOCK `wb` | `src/mlclock_sim/policies/mlclock.py` | `1.0` | Initial bias weight |
| Policy capacity | all policy constructors | required | Set indirectly through `--cache-sizes` |

## Current Fixed Modeling Assumptions

| Aspect | Current behavior |
|---|---|
| Request expansion | Each trace row expands into all touched pages |
| Access metric | `requests` means page-level accesses |
| Row metric | `trace_rows` means original parseable trace rows |
| Storage cost model | No CLI-exposed elapsed-time latency parameters yet |
| Readahead / prefetch | Not modeled |
| Background writeback | Not modeled |
| I/O coalescing | Not modeled |
| Request-level partial-hit metric | Not modeled |

## Practical Summary

The main experimental knobs you can truthfully say are available today are:

1. workload / trace choice
2. algorithm choice
3. cache size or cache-size ratio
4. page size
5. block size
6. ML-CLOCK learning rate
7. cache-sharing scope
8. hybrid local/global split
