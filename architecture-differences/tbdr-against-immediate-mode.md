# Tile-based deferred rendering against immediate-mode GPUs

## The model

An **immediate-mode** GPU (the usual desktop and console design) shades triangles as they arrive and reads and writes full-size render targets in memory through caches. A **tile-based deferred** GPU (Apple's) first runs the vertex stage for the whole pass and **bins** primitives into small screen tiles, then shades each tile entirely **on chip** and writes the result out once at the end of the pass.

| | Immediate-mode | Apple TBDR |
|---|---|---|
| Render target traffic | every blend and depth test can touch memory (through caches) | blends and depth tests stay in tile memory; memory is touched at pass **load** and **store** |
| What a pass boundary costs | little (a barrier, maybe a cache flush) | a store of the attachments and a load of the next pass's (unless dont-care or memoryless) |
| Many small passes | cheap | **can be** the main cost; measure the boundary beside its real neighbours before merging ([pass-fusion](../cards/pass-fusion.md): in our frames merging and boundary trims measured nothing, a boundary's cost hid behind neighbouring work, and on mostly untouched targets a boundary was nearly free) |
| Overdraw | shaded unless an early depth test culls | opaque overdraw is removed by hidden-surface removal before shading, if nothing defeats it |
| Intermediate targets | live in memory | can be **memoryless** (tile memory only) when read only inside the pass |

## Load and store actions

Every render pass declares for each attachment a load action (load, clear, dont-care) and a store action (store, dont-care, multisample resolve). They replace the "clear" and "discard contents" calls of other APIs and are where bandwidth is saved: never load what you overwrite, never store what nothing reads ([render-area-and-dontcare-actions](../cards/render-area-and-dontcare-actions.md), [traffic-trims](../cards/traffic-trims.md)).

## Hidden-surface removal (HSR) and what defeats it

HSR removes the shading of opaque fragments that a later fragment in the same tile will cover. It is lost, in whole or part, by anything that forces the shader to run before visibility is known, per platform guidance:

**Measured (a bench):** a fragment shader that merely contains a device-memory store loses deferred removal, while early depth testing survived ([hsr-safe-shaders](../cards/hsr-safe-shaders.md)).

**Platform guidance, not our measurement:**

- `discard_fragment()`, writing depth from the fragment shader, alpha-to-coverage;
- blending (translucent geometry is shaded in order) and a draw order that is not roughly near-to-far for opaque geometry.

A depth pre-pass, common on immediate-mode GPUs, may be redundant on Apple GPUs: test before keeping it. Our one data point cuts the other way: where a pre-pass exists, a shader that defeats deferred removal costs little, because the pre-pass already culled.

## Tile memory and tile shading

Tile memory can be read by later draws in the same pass at the pixel's own position (programmable blending / framebuffer-fetch style reads, tile shaders, imageblocks). This replaces "render to texture then sample" for same-pixel effects and avoids splitting the pass ([same-pass-tile-reads](../cards/same-pass-tile-reads.md)). Cross-pixel reads (blur, filters) still need the whole attachment and a pass boundary. A same-pixel read is exact only when the read really is at the fragment's own pixel, which has to be proved from the shader.

## SIMD width

Apple GPUs run 32 threads per SIMD group (32 is what one renderer assumes for thread groups; not otherwise verified here). Several desktop GPUs also use 32; others use 64 (some modes) or other widths **(unverified for any given chip)**. Code that assumes a width (subgroup operations, shared-memory reductions) should query it: either of two MSL attributes (`thread_execution_width`, `threads_per_simdgroup`; they cannot be declared together, so they look like two names for one value) or `threadExecutionWidth` on the pipeline state.

## Registers and occupancy

Each shader uses some number of registers per thread; the more it uses, the fewer threads can be in flight, and above the register file's budget it **spills** to memory. On M1 and M2 the allocation is understood to be fixed per shader (expected, measurement pending); dynamic allocation ("Dynamic Caching") is documented as starting with the next generation. Spill is usually what costs time, more than instruction count: see [hardware/m1-m2.md](../hardware/m1-m2.md) and [flag-driven-dispatch-specialization](../cards/flag-driven-dispatch-specialization.md).

## Half precision

Metal has a native `half` type. Whether `half` arithmetic is faster than `float` depends on the GPU and the instruction mix: measure. Translating a source's half operations by widening to float and repacking costs conversions and registers; see [half-widened-and-repacked](../cards/half-widened-and-repacked.md) for the rounding facts (add, subtract and multiply are exact when widened; fused multiply-add is the open case).

## Unified memory

CPU and GPU share one memory. There is no "upload to VRAM" copy and no separate pool to size: a shared-storage buffer written by the CPU is visible to the GPU. Costs shift to **residency** (what the OS can compress or page, and what the GPU keeps wired) and to total footprint on a 16 GB machine. See [process/disk-space.md](../process/disk-space.md) and [known-issues](../known-issues/mapped-file-page-in-stall-under-periodic-sync.md).
