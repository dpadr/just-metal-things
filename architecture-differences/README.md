# Architecture differences: source GPUs and APIs against Apple's

For someone bringing work from a desktop or console GPU (immediate-mode, discrete or separate memory, Vulkan / DirectX / console APIs) to Apple GPUs. Scratch tables and examples; **it is worth verifying each row against the SDK headers and Apple's feature tables for your hardware**. Items marked **(unverified)** are from general knowledge and were not exercised.

![An immediate-mode GPU writing every draw's pixels to memory, against a tile-based GPU that keeps each tile's pixels on chip, removes hidden surfaces, and loads or stores only at the pass edges](../assets/tbdr-vs-immediate.svg)

| Page | Covers |
|---|---|
| [tbdr-against-immediate-mode.md](tbdr-against-immediate-mode.md) | tile memory, load/store, hidden-surface removal and what defeats it, passes, SIMD width, registers and occupancy, fp16 |
| [conventions.md](conventions.md) | clip space, depth range, NDC, texture origin, primitive types, sampler differences (border colours), texture formats and swizzles |
| [queues-barriers-aliasing.md](queues-barriers-aliasing.md) | queue model, barriers and hazards, aliasing and visibility, memory model |
| [missing-or-different.md](missing-or-different.md) | stages and features with no direct Metal equivalent, and the usual replacement |

Related: [examples/source-apis](../examples/source-apis/formats.md) (format mapping, layouts, patterns), [cards](../cards/README.md), [hardware](../hardware/README.md).
