---
id: runtime-constant-helper
title: Put a value the renderer sets once behind a function constant
renderer: [forward, deferred, tiled, compute-heavy]
hardware: [m2]
bottleneck: [shader-bound]
effort: shader-code
exactness: exact-with-proof
detect:
  tool: shader-statistics, pairbench
  threshold: "a table value read and branched on at every call site although it never changes"
suited_for: ["emitted MSL that loads a value from a table and branches on it per use, where the value is fixed for the pipeline"]
not_suited_for: ["values that really vary per draw"]
status: bench-only
links: [tools/README.md#apple, cards/README.md]
---

# Put a value the renderer sets once behind a function constant

## Symptom it fixes

A load, a compare and a branch per use, and a branch the compiler cannot fold away.

## What it is suited for

Helpers that read a render-scale-like value (1.0 in the common case) from a table and branch on it at every fetch.

## What it is not suited for, and why

- Values that genuinely vary between draws need to stay dynamic.
- Each function-constant combination is another pipeline to compile: keep the number of combinations small.
- Gains were small in what was measured; expect no more than a few instructions per use.

## How to tell which shape you have

1. Find the pattern in your emitted MSL (a table read compared with a constant, repeated at call sites); a translator's own output or a command-line SPIR-V-to-MSL run both work ([tools](../tools/README.md)).
2. Rank shaders by spill and register peak first; instruction count only between equals. Look at the pattern in the hottest few.
3. Compare registers, spill and time before and after on recorded scenes (pairbench), with an A/A beside it. If nothing moves on your shaders, rule the card out.

## The change

Make the value a function constant and set it when the pipeline is built.

```metal
// toy_const_before.metal
float2 scale_uv_before(float2 uv, constant float *table, uint k) {
    float s = table[k];
    return s != 1.0f ? uv * s : uv;
}
// toy_const_after.metal
constant bool kScaled [[function_constant(0)]];
float2 scale_uv_after(float2 uv, constant float *table, uint k) {
    return kScaled ? uv * table[k] : uv;
}
```

## Exactness

Exact when the constant is derived from the table's actual contents (false only when every entry is exactly 1.0) and pipelines are rebuilt if the table can ever change.

## Data points

**Offline bench, constant-reference scenes excluded.** An earlier version of these figures was marked pending because the bench could render a constant reference frame (meaningless timing, trivial exactness). The bench verdicts were recomputed without those scenes; no direction changed. Figures are changes in time, median over scenes / draw-weighted. Measured under fast math. **Pending re-check:** bench re-run after fixes to the bench's bindings (an unbound buffer and an off-by-one in the texture-pool allocation made pool textures read zero in some scenes); the figures below have not changed.

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: offline shader bench
  bottleneck: [shader-bound]
  change: helper value moved behind a function constant (the pixel-shader case)
  result: "neutral; A/A: not recorded; runs: not recorded"
  exactness: exact-with-proof
  confidence: pending-recheck   # bench re-run after fixes to the bench's bindings
  shape_note: "the saved branch is cheap, and extra pipeline variants cost compile time"
```
