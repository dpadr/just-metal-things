# Hardware axis

Every data point names the hardware it was measured on. All data so far comes from one M2-class Mac; nothing is claimed for M1, which is unmeasured here.

| Family | Page | State | Where findings likely flip |
|---|---|---|---|
| M1 / M2 (expected: registers allocated per shader up front, no Dynamic Caching; measurement pending) | [m1-m2.md](m1-m2.md) | our data (M2, 16 GB fanless); M1 not measured | baseline for every number here |
| M3 and later (Dynamic Caching, hardware ray tracing, on-device profiling; all unverified) | [m3-plus.md](m3-plus.md) | **[placeholder]** | Register-step costs and the flexible-pipeline jump at the register ceiling are the first to re-measure; spill-driven rules may shrink; Universal Texture Compression (reported from M5, unverified) changes the compression-flag findings |
| A-series (iPhone) | [a-series.md](a-series.md) | **[placeholder]**, not measured here | thermal limits sooner; argument-table limits; say which math mode you measured under |
| Fan against fanless | (see [method](../method/measuring.md)) | noted | heat is a confound to log, not a finding |

Memory class matters as much as the chip: a technique that grows a cache or buffer may fit a 24 GB machine and page a 16 GB one. State the memory with every number.
