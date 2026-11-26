---
id: size-optimized-compile
title: Compile spilling shaders for size
renderer: [forward, deferred, tiled, compute-heavy]
hardware: [m2]
bottleneck: [shader-register-pressure]
effort: bench
exactness: approximate
detect:
  tool: shader-statistics, pairbench
  threshold: "spill bytes per shader: large for the hot ones"
suited_for: ["shaders with large spill"]
not_suited_for: ["shaders under the register ceiling: the size-optimized form loses there"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Compile spilling shaders for size

## Symptom it fixes

A shader spills registers and runs slowly, and no source change is on offer.

## What it is suited for

Hot shaders with large spill, compiled with the size optimization level. (Re-rolling an unrolled loop is a source rewrite, not a compiler option: see [reroll-unrolled-loops](reroll-unrolled-loops.md).)

## What it is not suited for, and why

- Shaders near the register ceiling without large spill got slower with the size form.
- Some shaders were not bit-identical in output under it: prove exactness per shader.
- Spill is the cost, not instruction count: judge by spill and time, not by size.

## How to tell which shape you have

1. Collect spill bytes per shader from shader statistics.
2. Rank by spill and by fragment time.
3. Build the top few with the size optimization level and compare spill and time; keep it only for the shaders that improve.

## The change

Compile the spilling shaders with size optimization: the run-time library option exists (`MTLCompileOptions` `optimizationLevel` with a size level), but the figures here used the offline compiler's size flag, so measure the route you will ship. Put them in a separate library, and leave the rest at the default level. Choose per shader, not globally.

## Exactness

Not exact by default: some shaders differed in output. Prove each one by pixel diff over recorded scenes.

## Data points

**Pending re-check:** both figures come from offline shader benches that may have rendered a constant reference.

```yaml
- renderer: forward
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [shader-register-pressure]
  change: size-optimized compile of high-spill shaders
  result: "about -11 % on one fill-heavy shader with large spill; slower on shaders near the register ceiling; four lit shaders not bit-identical (attributed to fusion differences); A/A: not recorded; runs: not recorded"
  exactness: approximate
  confidence: pending-recheck   # offline bench: re-check before relying on it
  shape_note: "a gain only where spill was large; offline compiler size flag; offline bench"
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [shader-register-pressure]
  change: size-optimized compile of one shader
  result: "spill 176 to 128 bytes, 9 to 12 % faster; A/A: not recorded; runs: not recorded"
  exactness: exact-with-proof
  confidence: pending-recheck   # offline bench: re-check before relying on it
  shape_note: "spill removed, not instructions; a figure from a separate measurement"
```
