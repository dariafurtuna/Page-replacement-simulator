# Workload Characteristics

This file summarizes the workload families currently used in this repository under the
simulator's current page-expanded semantics.

Important scope notes:

- Access-oriented columns in the tables below use page-expanded simulator semantics.
- `Trace rows`, request-size columns, and the `4 KB dominant` tag remain based on original
  parseable trace rows.
- `small ikki`, `small webmail`, and `small webmail+online` are aggregated over all files in
  those folders.
- `proj_4_1mil` is the truncated Cambridge/MSR `proj_4` trace, not the full volume trace.
- `Financial2.spc` and `WebSearch3.spc` each contain a tiny number of invalid SPC records
  (zero-byte, malformed, or negative-LBA rows) that are skipped by the current parser.

## Metric Table

| Workload | Source family | Conceptual meaning | Subtraces | Trace rows | Page accesses | Unique pages | Page accesses / unique page | Read % | Write % | Avg trace req size (bytes) | Most common trace req size | Reused page-access % |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `casa-110108-112108.1.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 1), PID-aware | 1 | 972,714 | 1,004,502 | 149,843 | 6.70 | 4.59% | 95.41% | 4,227 | 4,096 | 85.08% |
| `small ikki` | FIU revised | Aggregated `ikki` family, strongly write-dominated | 17 | 2,925,769 | 3,746,539 | 455,378 | 8.23 | 26.76% | 73.24% | 5,245 | 4,096 | 87.85% |
| `small webmail` | FIU revised | Aggregated `webmail` family, mail/web service-like access mix | 20 | 7,795,755 | 7,795,755 | 175,385 | 44.45 | 18.14% | 81.86% | 4,096 | 4,096 | 97.75% |
| `small webmail+online` | FIU revised | Aggregated combined `webmail+online` family, mixed mail + web/application behavior | 21 | 14,294,095 | 14,294,095 | 196,533 | 72.73 | 21.80% | 78.20% | 4,096 | 4,096 | 98.63% |
| `proj_4_1mil` | Cambridge/MSR CSV | First ~1M requests from enterprise volume `proj`, disk 4 | 1 | 1,005,534 | 2,629,032 | 988,142 | 2.66 | 92.35% | 7.65% | 6,611 | 4,096 | 62.41% |
| `proj_4` | Cambridge/MSR CSV | Full enterprise volume trace `proj`, disk 4 | 1 | 6,465,639 | 44,450,848 | 32,453,536 | 1.37 | 99.19% | 0.81% | 24,020 | 4,096 | 26.99% |
| `web_0` | Cambridge/MSR CSV | Enterprise volume trace `web`, disk 0, web-facing server family | 1 | 2,029,945 | 9,642,398 | 1,915,690 | 5.03 | 53.59% | 46.41% | 15,352 | 4,096 | 80.13% |
| `prxy_0` | Cambridge/MSR CSV | Enterprise volume trace `prxy`, disk 0, extremely write-heavy host volume | 1 | 12,518,968 | 22,642,550 | 230,657 | 98.17 | 3.61% | 96.39% | 4,875 | 1,024 | 98.98% |
| `hm_0` | Cambridge/MSR CSV | Enterprise volume trace `hm`, disk 0, mixed-I/O host volume | 1 | 3,993,316 | 8,985,487 | 610,404 | 14.72 | 32.65% | 67.35% | 8,185 | 4,096 | 93.21% |
| `mds_0` | Cambridge/MSR CSV | Enterprise volume trace `mds`, disk 0, write-heavy host volume | 1 | 1,211,034 | 2,916,662 | 818,174 | 3.56 | 29.61% | 70.39% | 9,417 | 4,096 | 71.95% |
| `prn_0` | Cambridge/MSR CSV | Enterprise volume trace `prn`, disk 0, write-heavy host volume | 1 | 5,585,886 | 17,635,766 | 3,886,547 | 4.54 | 19.79% | 80.21% | 11,358 | 512 | 77.96% |
| `rsrch_0` | Cambridge/MSR CSV | Enterprise volume trace `rsrch`, disk 0, write-heavy high-reuse host volume | 1 | 1,433,655 | 3,254,278 | 93,773 | 34.70 | 11.22% | 88.78% | 9,144 | 4,096 | 97.12% |
| `src1_0` | Cambridge/MSR CSV | Enterprise volume trace `src1`, disk 0, mixed-I/O large-request host volume | 1 | 37,415,613 | 405,910,929 | 31,787,377 | 12.77 | 47.42% | 52.58% | 44,147 | 65,536 | 92.17% |
| `src1_2` | Cambridge/MSR CSV | Enterprise volume trace `src1`, disk 2, system-disk volume with write-heavy high-reuse behavior | 1 | 1,907,773 | 14,024,860 | 520,894 | 26.92 | 16.78% | 83.22% | 29,812 | 4,096 | 96.29% |
| `src2_0` | Cambridge/MSR CSV | Enterprise volume trace `src2`, disk 0, write-heavy high-reuse host volume | 1 | 1,557,814 | 2,999,229 | 187,918 | 15.96 | 12.45% | 87.55% | 7,379 | 4,096 | 93.73% |
| `stg_0` | Cambridge/MSR CSV | Enterprise volume trace `stg`, disk 0, write-heavy storage-facing volume | 1 | 2,030,915 | 6,098,667 | 1,668,913 | 3.65 | 31.76% | 68.24% | 11,853 | 4,096 | 72.63% |
| `ts_0` | Cambridge/MSR CSV | Enterprise volume trace `ts`, disk 0, write-heavy high-reuse host volume | 1 | 1,801,734 | 4,216,457 | 239,289 | 17.62 | 25.89% | 74.11% | 9,220 | 4,096 | 94.32% |
| `usr_0` | Cambridge/MSR CSV | Enterprise volume trace `usr`, disk 0, near-balanced mixed-I/O volume | 1 | 2,237,889 | 12,873,274 | 646,969 | 19.90 | 72.15% | 27.85% | 23,212 | 4,096 | 94.97% |
| `wdev_0` | Cambridge/MSR CSV | Enterprise volume trace `wdev`, disk 0, write-heavy high-reuse host volume | 1 | 1,143,261 | 2,654,824 | 138,102 | 19.22 | 27.30% | 72.70% | 9,296 | 4,096 | 94.80% |
| `Financial2.spc` | UMass SPC | Financial storage trace with multi-ASU SPC records; read-heavy with very small requests and very high reuse | 1 | 3,698,864 | 5,436,254 | 117,212 | 46.38 | 81.05% | 18.95% | 2,449 | 512 | 97.84% |
| `WebSearch1.spc` | UMass SPC | Search-engine storage trace with multi-ASU SPC records; overwhelmingly read-dominated and wide-footprint | 1 | 1,055,448 | 3,996,352 | 1,310,018 | 3.05 | 99.99% | 0.01% | 15,509 | 8,192 | 67.22% |
| `WebSearch2.spc` | UMass SPC | Search-engine storage trace with multi-ASU SPC records; overwhelmingly read-dominated | 1 | 4,579,809 | 17,255,078 | 1,693,348 | 10.19 | 99.99% | 0.01% | 15,432 | 8,192 | 90.19% |
| `WebSearch3.spc` | UMass SPC | Search-engine storage trace with multi-ASU SPC records; overwhelmingly read-dominated | 1 | 4,261,705 | 16,410,264 | 1,689,892 | 9.71 | 99.98% | 0.02% | 15,772 | 8,192 | 89.70% |
| `casa-110108-112108.2.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 2), PID-aware | 1 | 1,061,043 | 1,061,248 | 96,057 | 11.05 | 0.07% | 99.93% | 4,097 | 4,096 | 90.95% |
| `casa-110108-112108.3.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 3), PID-aware | 1 | 1,132,254 | 1,133,592 | 135,298 | 8.38 | 0.25% | 99.75% | 4,101 | 4,096 | 88.06% |
| `casa-110108-112108.4.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 4), PID-aware | 1 | 1,257,733 | 1,266,327 | 149,987 | 8.44 | 1.18% | 98.82% | 4,124 | 4,096 | 88.16% |
| `casa-110108-112108.5.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 5), PID-aware | 1 | 1,123,716 | 1,143,778 | 122,014 | 9.37 | 2.79% | 97.21% | 4,169 | 4,096 | 89.33% |
| `casa-110108-112108.6.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 6), PID-aware | 1 | 1,271,300 | 1,276,281 | 139,320 | 9.16 | 0.54% | 99.46% | 4,112 | 4,096 | 89.08% |
| `casa-110108-112108.7.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 7), PID-aware | 1 | 1,140,932 | 1,145,783 | 110,574 | 10.36 | 0.52% | 99.48% | 4,113 | 4,096 | 90.35% |
| `casa-110108-112108.8.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 8), PID-aware | 1 | 13,915 | 13,976 | 2,206 | 6.34 | 0.99% | 99.01% | 4,114 | 4,096 | 84.22% |
| `casa-110108-112108.9.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 9), PID-aware | 1 | 999,594 | 1,019,408 | 176,300 | 5.78 | 7.11% | 92.89% | 4,177 | 4,096 | 82.71% |
| `casa-110108-112108.10.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 10), PID-aware | 1 | 0 | 0 | 0 | 0.00 | 0.00% | 0.00% | 0 | 0 | 0.00% |
| `casa-110108-112108.11.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 11), PID-aware | 1 | 0 | 0 | 0 | 0.00 | 0.00% | 0.00% | 0 | 0 | 0.00% |
| `casa-110108-112108.12.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 12), PID-aware | 1 | 0 | 0 | 0 | 0.00 | 0.00% | 0.00% | 0 | 0 | 0.00% |
| `casa-110108-112108.13.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 13), PID-aware | 1 | 0 | 0 | 0 | 0.00 | 0.00% | 0.00% | 0 | 0 | 0.00% |
| `casa-110108-112108.14.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 14), PID-aware | 1 | 0 | 0 | 0 | 0.00 | 0.00% | 0.00% | 0 | 0 | 0.00% |
| `casa-110108-112108.15.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 15), PID-aware | 1 | 0 | 0 | 0 | 0.00 | 0.00% | 0.00% | 0 | 0 | 0.00% |
| `casa-110108-112108.16.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 16), PID-aware | 1 | 0 | 0 | 0 | 0.00 | 0.00% | 0.00% | 0 | 0 | 0.00% |
| `casa-110108-112108.17.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 17), PID-aware | 1 | 0 | 0 | 0 | 0.00 | 0.00% | 0.00% | 0 | 0 | 0.00% |
| `casa-110108-112108.18.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 18), PID-aware | 1 | 0 | 0 | 0 | 0.00 | 0.00% | 0.00% | 0 | 0 | 0.00% |
| `casa-110108-112108.19.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 19), PID-aware | 1 | 0 | 0 | 0 | 0.00 | 0.00% | 0.00% | 0 | 0 | 0.00% |
| `casa-110108-112108.20.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 20), PID-aware | 1 | 0 | 0 | 0 | 0.00 | 0.00% | 0.00% | 0 | 0 | 0.00% |
| `casa-110108-112108.21.blkparse` | FIU blkparse | Single host-volume block trace (`casa`, disk 21), PID-aware | 1 | 0 | 0 | 0 | 0.00 | 0.00% | 0.00% | 0 | 0 | 0.00% |
| `hm_1` | Cambridge/MSR CSV | Enterprise volume trace `hm`, disk 1 | 1 | 609,311 | 2,310,310 | 51,903 | 44.51 | 93.83% | 6.17% | 15,525 | 8,192 | 97.75% |
| `mds_1` | Cambridge/MSR CSV | Enterprise volume trace `mds`, disk 1 | 1 | 1,637,711 | 24,893,598 | 22,118,328 | 1.13 | 97.91% | 2.09% | 58,162 | 65,536 | 11.15% |
| `prn_1` | Cambridge/MSR CSV | Enterprise volume trace `prn`, disk 1 | 1 | 11,233,411 | 55,663,569 | 21,209,710 | 2.62 | 85.48% | 14.52% | 20,277 | 4,096 | 61.90% |
| `proj_0` | Cambridge/MSR CSV | Enterprise volume trace `proj`, disk 0 | 1 | 4,224,524 | 40,366,612 | 833,112 | 48.45 | 5.93% | 94.07% | 38,948 | 65,536 | 97.94% |
| `proj_1` | Cambridge/MSR CSV | Enterprise volume trace `proj`, disk 1 | 1 | 23,639,742 | 228,051,560 | 183,106,310 | 1.25 | 95.96% | 4.04% | 35,244 | 65,536 | 19.71% |
| `proj_2` | Cambridge/MSR CSV | Enterprise volume trace `proj`, disk 2 | 1 | 29,266,482 | 340,229,006 | 107,516,091 | 3.16 | 85.93% | 14.07% | 43,463 | 65,536 | 68.40% |
| `proj_3` | Cambridge/MSR CSV | Enterprise volume trace `proj`, disk 3 | 1 | 2,244,644 | 7,715,196 | 1,533,213 | 5.03 | 89.56% | 10.44% | 9,980 | 4,096 | 80.13% |
| `prxy_1` | Cambridge/MSR CSV | Enterprise volume trace `prxy`, disk 1, proxy-facing server family | 1 | 168,638,964 | 553,769,020 | 3,593,602 | 154.10 | 64.55% | 35.45% | 12,854 | 8,192 | 99.35% |
| `rsrch_1` | Cambridge/MSR CSV | Enterprise volume trace `rsrch`, disk 1 | 1 | 13,780 | 42,413 | 28,775 | 1.47 | 0.38% | 99.62% | 12,466 | 4,096 | 32.16% |
| `rsrch_2` | Cambridge/MSR CSV | Enterprise volume trace `rsrch`, disk 2 | 1 | 207,587 | 419,650 | 194,284 | 2.16 | 64.99% | 35.01% | 4,184 | 4,096 | 53.70% |
| `src1_1` | Cambridge/MSR CSV | Enterprise volume trace `src1`, disk 1 | 1 | 45,746,222 | 398,754,515 | 31,545,608 | 12.64 | 98.00% | 2.00% | 35,584 | 32,768 | 92.09% |
| `src2_1` | Cambridge/MSR CSV | Enterprise volume trace `src2`, disk 1 | 1 | 657,774 | 9,753,881 | 5,034,303 | 1.94 | 99.51% | 0.49% | 60,724 | 65,536 | 48.39% |
| `src2_2` | Cambridge/MSR CSV | Enterprise volume trace `src2`, disk 2 | 1 | 1,156,885 | 17,426,256 | 5,325,043 | 3.27 | 36.29% | 63.71% | 57,606 | 65,536 | 69.44% |
| `stg_1` | Cambridge/MSR CSV | Enterprise volume trace `stg`, disk 1 | 1 | 2,196,861 | 22,466,315 | 20,936,004 | 1.07 | 93.00% | 7.00% | 41,793 | 65,536 | 6.81% |
| `usr_1` | Cambridge/MSR CSV | Enterprise volume trace `usr`, disk 1 | 1 | 45,283,980 | 605,788,304 | 172,674,631 | 3.51 | 96.93% | 3.07% | 50,632 | 65,536 | 71.50% |
| `usr_2` | Cambridge/MSR CSV | Enterprise volume trace `usr`, disk 2 | 1 | 10,570,046 | 126,559,875 | 99,463,868 | 1.27 | 92.93% | 7.07% | 44,875 | 65,536 | 21.41% |
| `wdev_1` | Cambridge/MSR CSV | Enterprise volume trace `wdev`, disk 1 | 1 | 1,055 | 1,354 | 369 | 3.67 | 0.00% | 100.00% | 5,249 | 4,096 | 72.75% |
| `wdev_2` | Cambridge/MSR CSV | Enterprise volume trace `wdev`, disk 2 | 1 | 181,266 | 369,098 | 20,842 | 17.71 | 0.09% | 99.91% | 8,339 | 4,096 | 94.35% |
| `wdev_3` | Cambridge/MSR CSV | Enterprise volume trace `wdev`, disk 3 | 1 | 682 | 1,586 | 316 | 5.02 | 11.66% | 88.34% | 5,429 | 4,096 | 80.08% |
| `web_1` | Cambridge/MSR CSV | Enterprise volume trace `web`, disk 1, web-facing server family | 1 | 160,891 | 1,335,196 | 980,813 | 1.36 | 81.83% | 18.17% | 29,765 | 65,536 | 26.54% |
| `web_2` | Cambridge/MSR CSV | Enterprise volume trace `web`, disk 2, web-facing server family | 1 | 5,175,368 | 74,233,826 | 17,636,571 | 4.21 | 99.67% | 0.33% | 54,690 | 65,536 | 76.24% |
| `web_3` | Cambridge/MSR CSV | Enterprise volume trace `web`, disk 3, web-facing server family | 1 | 31,380 | 331,109 | 154,720 | 2.14 | 59.88% | 40.12% | 39,057 | 16,384 | 53.27% |

## Characteristic Matrix

Thresholds used for the coarse tags below:

- `Read-heavy`: page-access read percentage >= 70%
- `Write-heavy`: page-access write percentage >= 70%
- `High reuse`: reused page-access percentage >= 90%
- `Wide footprint`: page accesses per unique page < 5
- `4 KB dominant`: most common raw trace request size = 4096 bytes
- `Aggregated`: workload is composed of multiple subtraces

| Workload | Read-heavy | Write-heavy | High reuse | Wide footprint | 4 KB dominant | Aggregated | Notes |
|---|---|---|---|---|---|---|---|
| `casa-110108-112108.1.blkparse` | - | Y | - | - | Y | - | Extremely write-heavy; PID-aware blkparse trace |
| `small ikki` | - | Y | - | - | Y | Y | Write-heavy with decent reuse |
| `small webmail` | - | Y | Y | - | Y | Y | Strong reuse / locality under current model |
| `small webmail+online` | - | Y | Y | - | Y | Y | Strongest reuse among current FIU-style aggregates |
| `proj_4_1mil` | Y | - | - | Y | Y | - | Read-heavy, very large footprint relative to reuse |
| `proj_4` | Y | - | - | Y | Y | - | Same pattern as `proj_4_1mil`, but much larger and with bigger requests |
| `web_0` | - | - | - | - | Y | - | Large multi-page requests shift this Cambridge/MSR trace toward a near-balanced page-access mix |
| `prxy_0` | - | Y | Y | - | - | - | Extremely write-heavy; 1 KB requests dominate |
| `hm_0` | - | - | Y | - | Y | - | Mixed I/O with good reuse and 4 KB-dominant requests |
| `mds_0` | - | Y | - | Y | Y | - | Write-heavy after expansion, but with a broad page footprint |
| `prn_0` | - | Y | - | Y | - | - | Write-heavy after expansion; 512 B requests still dominate the raw trace rows |
| `rsrch_0` | - | Y | Y | - | Y | - | Very strong reuse with a compact Cambridge footprint |
| `src1_0` | - | - | Y | - | - | - | Largest requests among current Cambridge disk-0 traces; mixed I/O |
| `src1_2` | - | Y | Y | - | Y | - | `src1` system-disk trace; write-heavy with strong reuse |
| `src2_0` | - | Y | Y | - | Y | - | Write-heavy with strong reuse |
| `stg_0` | - | - | - | Y | Y | - | Large requests create a broad footprint and lower page-level write dominance |
| `ts_0` | - | Y | Y | - | Y | - | Write-heavy with strong reuse |
| `usr_0` | Y | - | Y | - | Y | - | Large read requests make the page-access mix strongly read-heavy with good reuse |
| `wdev_0` | - | Y | Y | - | Y | - | Write-heavy with strong reuse |
| `Financial2.spc` | Y | - | Y | - | - | - | UMass SPC multi-ASU trace; read-heavy financial workload with 512 B-dominant requests |
| `WebSearch1.spc` | Y | - | - | Y | - | - | UMass SPC multi-ASU trace; almost entirely reads with a very wide footprint and 8 KB-dominant requests |
| `WebSearch2.spc` | Y | - | Y | - | - | - | UMass SPC multi-ASU trace; almost entirely reads with strong page-level reuse and 8 KB-dominant requests |
| `WebSearch3.spc` | Y | - | - | - | - | - | UMass SPC multi-ASU trace; almost entirely reads with 8 KB-dominant requests |
| `casa-110108-112108.2.blkparse` | - | Y | Y | - | Y | - | Extremely write-heavy; PID-aware blkparse trace |
| `casa-110108-112108.3.blkparse` | - | Y | - | - | Y | - | Extremely write-heavy; PID-aware blkparse trace |
| `casa-110108-112108.4.blkparse` | - | Y | - | - | Y | - | Extremely write-heavy; PID-aware blkparse trace |
| `casa-110108-112108.5.blkparse` | - | Y | - | - | Y | - | Extremely write-heavy; PID-aware blkparse trace |
| `casa-110108-112108.6.blkparse` | - | Y | - | - | Y | - | Extremely write-heavy; PID-aware blkparse trace |
| `casa-110108-112108.7.blkparse` | - | Y | Y | - | Y | - | Extremely write-heavy; PID-aware blkparse trace |
| `casa-110108-112108.8.blkparse` | - | Y | - | - | Y | - | Extremely write-heavy; PID-aware blkparse trace |
| `casa-110108-112108.9.blkparse` | - | Y | - | - | Y | - | Extremely write-heavy; PID-aware blkparse trace |
| `casa-110108-112108.10.blkparse` | - | - | - | - | - | - | Empty trace file; no parseable requests |
| `casa-110108-112108.11.blkparse` | - | - | - | - | - | - | Empty trace file; no parseable requests |
| `casa-110108-112108.12.blkparse` | - | - | - | - | - | - | Empty trace file; no parseable requests |
| `casa-110108-112108.13.blkparse` | - | - | - | - | - | - | Empty trace file; no parseable requests |
| `casa-110108-112108.14.blkparse` | - | - | - | - | - | - | Empty trace file; no parseable requests |
| `casa-110108-112108.15.blkparse` | - | - | - | - | - | - | Empty trace file; no parseable requests |
| `casa-110108-112108.16.blkparse` | - | - | - | - | - | - | Empty trace file; no parseable requests |
| `casa-110108-112108.17.blkparse` | - | - | - | - | - | - | Empty trace file; no parseable requests |
| `casa-110108-112108.18.blkparse` | - | - | - | - | - | - | Empty trace file; no parseable requests |
| `casa-110108-112108.19.blkparse` | - | - | - | - | - | - | Empty trace file; no parseable requests |
| `casa-110108-112108.20.blkparse` | - | - | - | - | - | - | Empty trace file; no parseable requests |
| `casa-110108-112108.21.blkparse` | - | - | - | - | - | - | Empty trace file; no parseable requests |
| `hm_1` | Y | - | Y | - | - | - | Read-heavy; with strong reuse; 8 KB requests dominate |
| `mds_1` | Y | - | - | Y | - | - | Read-heavy; with a wide footprint; 64 KB requests dominate |
| `prn_1` | Y | - | - | Y | Y | - | Read-heavy; with a wide footprint |
| `proj_0` | - | Y | Y | - | - | - | Extremely write-heavy; with strong reuse; 64 KB requests dominate |
| `proj_1` | Y | - | - | Y | - | - | Read-heavy; with a wide footprint; 64 KB requests dominate |
| `proj_2` | Y | - | - | Y | - | - | Read-heavy; with a wide footprint; 64 KB requests dominate |
| `proj_3` | Y | - | - | - | Y | - | Read-heavy |
| `prxy_1` | - | - | Y | - | - | - | Mixed-I/O; with strong reuse; 8 KB requests dominate |
| `rsrch_1` | - | Y | - | Y | Y | - | Extremely write-heavy; with a wide footprint |
| `rsrch_2` | - | - | - | Y | Y | - | Mixed-I/O; with a wide footprint |
| `src1_1` | Y | - | Y | - | - | - | Read-heavy; with strong reuse; 32 KB requests dominate |
| `src2_1` | Y | - | - | Y | - | - | Read-heavy; with a wide footprint; 64 KB requests dominate |
| `src2_2` | - | - | - | Y | - | - | Mixed-I/O; with a wide footprint; 64 KB requests dominate |
| `stg_1` | Y | - | - | Y | - | - | Read-heavy; with a wide footprint; 64 KB requests dominate |
| `usr_1` | Y | - | - | Y | - | - | Read-heavy; with a wide footprint; 64 KB requests dominate |
| `usr_2` | Y | - | - | Y | - | - | Read-heavy; with a wide footprint; 64 KB requests dominate |
| `wdev_1` | - | Y | - | Y | Y | - | Extremely write-heavy; with a wide footprint |
| `wdev_2` | - | Y | Y | - | Y | - | Extremely write-heavy; with strong reuse |
| `wdev_3` | - | Y | - | - | Y | - | Write-heavy |
| `web_1` | Y | - | - | Y | - | - | Read-heavy; with a wide footprint; 64 KB requests dominate |
| `web_2` | Y | - | - | Y | - | - | Read-heavy; with a wide footprint; 64 KB requests dominate |
| `web_3` | - | - | - | Y | - | - | Mixed-I/O; with a wide footprint; 16 KB requests dominate |

## Practical Reading

What you have covered so far:

- strongly write-heavy workloads
- read-heavy wide-footprint workloads (`proj_4_1mil`, `proj_4`, `WebSearch1.spc`)
- high-reuse aggregated FIU-style workloads (`small webmail`, `small webmail+online`)
- PID-aware blkparse input (`casa`)
- Cambridge/MSR CSV input across both read-heavy and write-heavy single-volume traces
- Cambridge/MSR single-volume traces with strong page-level reuse (`hm_0`, `prxy_0`, `rsrch_0`, `src1_0`, `src1_2`, `src2_0`, `ts_0`, `usr_0`, `wdev_0`)
- mixed-I/O Cambridge/MSR volumes under page-expanded accounting (`hm_0`, `src1_0`, `web_0`, `stg_0`)
- system-disk Cambridge/MSR behavior via `src1_2`
- multi-ASU SPC input (`Financial2.spc`, `WebSearch1.spc`, `WebSearch2.spc`, `WebSearch3.spc`)
- strongly read-dominated non-Cambridge input (`WebSearch1.spc`, `WebSearch2.spc`, `WebSearch3.spc`)
- read-heavy high-reuse SPC input with very small requests (`Financial2.spc`)
- strongly read-heavy, high-reuse large-request input (`usr_0`, `WebSearch2.spc`)
- non-4 KB-dominant traces (`Financial2.spc`, `WebSearch1.spc`, `WebSearch2.spc`, `WebSearch3.spc`, `prxy_0`, `prn_0`, `src1_0`)

What is still underrepresented:

- read-heavy workloads with very small footprints
- low-reuse workloads with tiny request sizes
- workloads with large one-time scans mixed with a small hot set
- balanced mixed-I/O workloads with very small request sizes
- PID-rich read-heavy workloads if you want to study `global` vs `local` vs `hybrid`

## Interpretation Guidance

- Access-related metrics in this file now follow page-expanded simulator semantics.
- Request-size columns remain based on original trace rows, so large requests can change
  read/write mix and reuse substantially without changing the dominant raw request size.
- High reuse does not guarantee high hit ratio. Reuse must occur soon enough to fit the
  tested cache size.
- Read-heavy does not imply cache-friendly behavior. `proj_4_1mil`, `proj_4`, and
  `WebSearch1.spc` are strongly read-heavy but still have wide footprints under the
  page-expanded model.
- Aggregated workloads often have stronger apparent reuse because repeated access patterns
  are observed across many related subtraces.
