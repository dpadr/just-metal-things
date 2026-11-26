---
id: denormal-flush-before-operation
title: Drop explicit denormal flushes before operations that already flush
renderer: [forward, deferred, tiled, compute-heavy]
hardware: [m2]
bottleneck: [shader-bound]
effort: shader-code
exactness: exact-with-proof
detect:
  tool: shader-statistics, pairbench
  threshold: "a flush feeding a multiply, add, fused multiply-add or compare in hot code"
suited_for: ["emitted MSL with a denormal flush before arithmetic or compares, on hardware that flushes denormal inputs there (measured on M2)"]
not_suited_for: ["flushes feeding operations that do not flush denormal inputs, or code compiled with a math mode that preserves denormals"]
status: bench-only
links: [tools/README.md#apple, cards/README.md]
---

# Drop explicit denormal flushes before operations that already flush

## Symptom it fixes

A compare and a select per operand, repeated across hot shaders, for something the GPU's arithmetic does already.

## What it is suited for

MSL that flushes each operand explicitly before a multiply, add, fused multiply-add or compare, to emulate a denormal-flushing source. The redundancy is a property of one GPU's arithmetic, measured on one hardware family (M2), not of MSL: where every consumer of the flushed value is a multiply, add, fused multiply-add or float compare, the flush is redundant there.

## What it is not suited for, and why

- Flushes feeding operations that do not themselves flush denormal inputs (a store, a conversion, a divide, a square root, min or max, a select, any bit-pattern use): keep them there.
- Compile-time constant folding uses ordinary IEEE arithmetic, so a flush on constant operands is not redundant in the same way.
- The hardware behaviour was measured in fast-math builds only.

## How to tell which shape you have

1. Find the pattern in your emitted MSL (`FLT_MIN` compared with `abs`); a translator's own output or a command-line SPIR-V-to-MSL run both work ([tools](../tools/README.md)).
2. Rank shaders by spill and register peak first; instruction count only between equals. Look at the pattern in the hottest few.
3. Compare registers, spill and time before and after on recorded scenes (pairbench), with an A/A beside it. If nothing moves on your shaders, rule the card out.

## The change

Drop the flush where every consumer is a multiply, add, fused multiply-add or compare; keep it elsewhere.

Toy illustration:

```metal
// toy_flush_before.metal
#include <metal_stdlib>
using namespace metal;
static float flush(float x) { return fabs(x) < FLT_MIN ? copysign(0.0f, x) : x; }
float madd_before(float x, float y, float z) {
    return fma(flush(x), flush(y), flush(z));
}
// toy_flush_after.metal
float madd_after(float x, float y, float z) {
    return fma(x, y, z);
}
```

## Exactness

Exact **up to the sign of zero**: the hardware flushes a denormal input to a zero that keeps its sign, so the toy flushes with `copysign`. A flush to positive zero (`? 0.0f : x`) would differ for negative denormals in anything that exposes the sign of zero (a reciprocal, a sign test, `copysign`). The measured check compared the raw operation against a sign-preserving flush. Prove it on your hardware with a pixel diff over recorded scenes plus the A/A floor.

## Data points

**Offline bench, constant-reference scenes excluded.** An earlier version of these figures was marked pending because the bench could render a constant reference frame (meaningless timing, trivial exactness). The bench verdicts were recomputed without those scenes; no direction changed. Figures are changes in time, median over scenes / draw-weighted. Measured under fast math. **Pending re-check:** bench re-run after fixes to the bench's bindings (an unbound buffer and an off-by-one in the texture-pool allocation made pool textures read zero in some scenes); the figures below have not changed.

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: offline shader bench
  bottleneck: [shader-bound]
  change: flushes dropped before multiply, add, fused multiply-add and compare
  result: "-1.73 % median, -4.34 % draw-weighted; A/A: not recorded; runs: not recorded"
  exactness: exact-with-proof
  confidence: pending-recheck   # bench re-run after fixes to the bench's bindings
  shape_note: "the saving is a few instructions per operand, so it shows in shaders dominated by such arithmetic; exact up to the sign of zero"
```
