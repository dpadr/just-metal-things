---
id: flat-index-reads
title: Read flat data through a flat view instead of row-then-component
renderer: [forward, deferred, tiled, compute-heavy]
hardware: [m2]
bottleneck: [shader-bound]
effort: shader-code
exactness: exact
detect:
  tool: shader-statistics, pairbench
  threshold: "`m[i >> 2][i & 3]` on an array of `float4` in hot code"
suited_for: ["emitted MSL that rebuilds row and component from one flat index on every read"]
not_suited_for: ["reads with a constant index, which the compiler already resolves"]
status: bench-only
links: [tools/README.md#apple, cards/README.md]
---

# Read flat data through a flat view instead of row-then-component

## Symptom it fixes

Row and component rebuilt per read of a uniform or constant array indexed by a flat word index.

## What it is suited for

Constant or uniform data stored as `float4` rows but addressed by a flat word index.

## What it is not suited for, and why

- Constant indices are folded by the compiler already.
- Check the alignment and address space of the cast; the flat view must cover exactly the same bytes.

## How to tell which shape you have

1. Find the pattern in your emitted MSL (shifts and masks of an index feeding a `float4` array subscript); a translator's own output or a command-line SPIR-V-to-MSL run both work ([tools](../tools/README.md)).
2. Rank shaders by spill and register peak first; instruction count only between equals. Look at the pattern in the hottest few.
3. Compare registers, spill and time before and after on recorded scenes (pairbench), with an A/A beside it. If nothing moves on your shaders, rule the card out.

## The change

Read through a flat `float` view with the single index.

```metal
// toy_flat_before.metal
float read_before(constant float4 *m, uint i) { return m[i >> 2][i & 3]; }
// toy_flat_after.metal
float read_after(constant float4 *m, uint i) {
    constant float *flat = (constant float *)m;
    return flat[i];
}
```

## Exactness

Exact **only when the rows are tightly packed four-float vectors**. Three-component rows, or rows inside a struct with padding, have no flat float layout. No bounds change either way.

## Data points

**Offline bench, constant-reference scenes excluded.** An earlier version of these figures was marked pending because the bench could render a constant reference frame (meaningless timing, trivial exactness). The bench verdicts were recomputed without those scenes; no direction changed. Figures are changes in time, median over scenes / draw-weighted. Measured under fast math. **Pending re-check:** bench re-run after fixes to the bench's bindings (an unbound buffer and an off-by-one in the texture-pool allocation made pool textures read zero in some scenes); the figures below have not changed.

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: offline shader bench
  bottleneck: [shader-bound]
  change: flat index in place of row-then-component reads
  result: "neutral; A/A: not recorded; runs: not recorded"
  exactness: exact
  confidence: pending-recheck   # bench re-run after fixes to the bench's bindings
  shape_note: "the saving, if any, scales with how many uniform words a shader reads"
```
