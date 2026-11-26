---
id: trunc-before-int-conversion
title: Remove trunc before a truncating integer conversion
renderer: [forward, deferred, tiled, compute-heavy, mesh-heavy]
hardware: [m2]
bottleneck: [shader-bound]
effort: shader-code
exactness: exact-with-proof
detect:
  tool: shader-statistics, pairbench
  threshold: "`int(trunc(x))` or `uint(max(trunc(x), 0))` in hot code"
suited_for: ["emitted MSL that rounds toward zero before a conversion that already rounds toward zero"]
not_suited_for: ["mesh and task shaders: the rewritten form was seen to crash the compiler"]
status: bench-only
links: [tools/README.md#apple, cards/README.md]
---

# Remove trunc before a truncating integer conversion

## Symptom it fixes

A rounding instruction before a conversion that already truncates toward zero.

## What it is suited for

Any MSL with `int(trunc(x))` or the unsigned form with a clamp.

## What it is not suited for, and why

- **Mesh and task shaders:** the rewritten form (trunc dropped) was seen to crash the Metal compiler on mesh and task shaders; filing status not confirmed here. Keep the `trunc` there, or test your toolchain first.
- Time-neutral in the shaders measured, so this is code removal, not a speedup. Worth doing only because it is exact and free.

## How to tell which shape you have

1. Find the pattern in your emitted MSL (`trunc` directly under an integer conversion); a translator's own output or a command-line SPIR-V-to-MSL run both work ([tools](../tools/README.md)).
2. Rank shaders by spill and register peak first; instruction count only between equals. Look at the pattern in the hottest few.
3. Compare registers, spill and time before and after on recorded scenes (pairbench), with an A/A beside it. If nothing moves on your shaders, rule the card out.

## The change

```metal
// toy_trunc_before.metal
int to_int_before(float x)  { return int(trunc(x)); }
uint to_uint_before(float x){ return uint(max(trunc(x), 0.0f)); }
// toy_trunc_after.metal
int to_int_after(float x)   { return int(x); }
uint to_uint_after(float x) { return uint(max(x, 0.0f)); }
```
Check out-of-range inputs separately: both forms must saturate or wrap the same way on your hardware.

## Exactness

Exact for in-range values; check range behaviour and prove with a pixel diff over recorded scenes.

## Data points

**Offline bench, constant-reference scenes excluded.** An earlier version of these figures was marked pending because the bench could render a constant reference frame (meaningless timing, trivial exactness). The bench verdicts were recomputed without those scenes; no direction changed. Figures are changes in time, median over scenes / draw-weighted. Measured under fast math. **Pending re-check:** bench re-run after fixes to the bench's bindings (an unbound buffer and an off-by-one in the texture-pool allocation made pool textures read zero in some scenes); the figures below have not changed.

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: offline shader bench
  bottleneck: [shader-bound]
  change: trunc removed before truncating conversions
  result: "neutral; A/A: not recorded; runs: not recorded"
  exactness: exact-with-proof
  confidence: pending-recheck   # bench re-run after fixes to the bench's bindings
  shape_note: "time-neutral in the shaders measured, although an instruction per conversion goes away; the trunc call and the conversion remain two operations in the compiler's intermediate output under all three math modes"
```
