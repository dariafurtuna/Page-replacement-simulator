# Model Assumptions

This repository implements a trace-driven page cache simulator for comparing
replacement policies such as FIFO, LRU, LFU, CLOCK, Sp.Clock, and ML-CLOCK.

The goal of this file is to define the modeling boundary clearly, so results
are interpreted consistently and defended on the right terms.

## What This Simulator Models

- A stream of block I/O requests parsed from a trace file.
- Expansion of each request into the full set of touched cache pages.
- Mapping each touched page to a logical `page_id`.
- A page cache with a fixed capacity measured in pages.
- Cache hits and misses for a chosen replacement policy.
- Dirty-page behavior under a write-back assumption:
  - a miss causes one storage read to bring the page in
  - evicting a dirty page causes one storage write
  - evicting a clean page causes no storage write
- Policy-specific metadata such as recency, frequency, reference bits, dirty
  ordering, ghost entries, and ML-CLOCK perceptron weights.
- Optional cache-sharing scopes:
  - `global`: one shared cache
  - `local`: per-PID isolated caches
  - `hybrid`: per-PID local caches plus a shared global pool

## What This Simulator Does Not Model

- The Linux kernel page cache implementation exactly.
- Kernel readahead, prefetching, background write-back, or flush daemons.
- Filesystem metadata behavior unless it is already present in the trace.
- Request reordering by the I/O scheduler.
- SSD/HDD controller internals such as FTL, garbage collection, wear leveling,
  queues, or NAND timing behavior.
- CPU scheduling, concurrency, interrupts, or lock contention.
- Full virtual memory behavior outside the replacement decision itself.
- Real elapsed runtime of the OS or storage stack.

This means the simulator is best understood as a replacement-policy model over a
trace, not as a full-system emulator.

## Trace Interpretation Assumptions

- The parser treats each row as one I/O request, which may expand into one
  or more page-level cache accesses.
- FIU revised format:
  - `<timestamp> <op> <lba> <size> ...`
- FIU blkparse-like format:
  - `<timestamp_us> <pid> <process> <lba> <size> <op> ...`
- Cambridge/MSR CSV format:
  - `Timestamp,Hostname,DiskNumber,Type,Offset,Size,ResponseTime`
- SPC trace format:
  - `ASU,LBA,Size,Opcode,Timestamp[,optional...]`
- Read/write detection:
  - any op containing `W` is treated as a write
  - otherwise any op containing `R` is treated as a read
  - if both appear, write wins
- Page mapping:
  - compute the byte range covered by the request
  - emit every `page_id` touched by that byte range
  - equivalent single-page formula: `page_id = byte_offset // page_size`
- Timestamps are normalized to seconds where necessary and are used for event
  ordering and ML-CLOCK reuse-distance calculations, not as real device latency.
- Traces without PID information are treated as `pid=0`.

## Cache Semantics

- Cache capacity is measured in pages, not bytes.
- The simulator is demand-paging only: a page enters cache when requested on a
  miss.
- A write hit marks the cached page dirty.
- A read hit does not clean a dirty page.
- Dirty state is attached to cached pages and affects eviction cost accounting.
- Storage reads and writes are logical counters derived from misses and dirty
  evictions.

## Policy Fidelity

The primary requirement for a policy implementation is semantic fidelity to the
algorithm being studied.

- If an implementation uses a different internal data structure but makes the
  same eviction decisions, it is considered an exact implementation.
- Example: LFU implemented with a heap is acceptable if it preserves:
  - lowest-frequency eviction
  - recency tie-break behavior
- Runtime differences between two exact implementations do not change hit/miss
  results, only simulator speed.

## ML-CLOCK-Specific Assumptions

ML-CLOCK is implemented as an algorithmic interpretation of Cho and Kang (2021)
within a trace-driven simulator.

- It models:
  - a CLOCK-like circular list
  - clean-hand and dirty-hand behavior
  - dirty-page ordering for sequential-write preference
  - ghost queue learning signals
  - perceptron prediction using reuse distance, reference count, and bias
- It does not claim to reproduce:
  - the authors' exact source code
  - kernel-level implementation details
  - the runtime cost of a native systems-language implementation

## Metrics and Their Meaning

Metrics that are directly meaningful in this simulator:

- `trace_rows`: parseable trace rows
- `requests`: page-level cache accesses after row expansion
- `hits`
- `misses`
- `hit_ratio`
- `storage_reads`
- `storage_writes`
- `dirty_evictions`
- `clean_evictions`

Metrics that are model-derived, not hardware-measured:

- any emulated elapsed time computed from operation counts and assumed
  latencies

Metrics that should not be interpreted as system behavior:

- wall-clock time of the Python simulator process

## Reproducibility Contract

When reporting results from this repository, the following should be stated:

- trace source and file name
- parser format used
- `block_size`
- `page_size`
- cache sizes or cache-size ratios
- scope mode (`global`, `local`, or `hybrid`)
- ML-CLOCK learning rate if ML-CLOCK is included
- whether a metric is measured directly from the simulator or derived from an
  external latency model

## Practical Interpretation

This simulator is appropriate for answering questions such as:

- Which replacement policy gives a higher hit ratio on this trace?
- How do storage read/write counts change with cache size?
- How do global and per-process sharing policies compare on the same request
  stream?
- Does ML-CLOCK improve policy-level outcomes on the modeled workloads?

It is not sufficient by itself to answer:

- How Linux would behave exactly on a given machine
- What wall-clock latency a real SSD would show
- How an OS implementation would scale under full system load

Those questions require kernel experiments, device measurements, or a richer
system model.
