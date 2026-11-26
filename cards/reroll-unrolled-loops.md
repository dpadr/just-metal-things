---
id: reroll-unrolled-loops
title: Re-roll an unrolled loop where the unrolled form spills
renderer: [forward, deferred, tiled, compute-heavy]
hardware: [m2]
bottleneck: [shader-register-pressure]
effort: shader-code
exactness: exact-with-proof
detect:
  tool: shader-statistics, pairbench
  threshold: "a hot shader whose unrolled loop body spills heavily"
suited_for: ["shaders whose source unrolled a loop so far that the unrolled form spills heavily"]
not_suited_for: ["shaders where the unrolled form does not spill: re-rolling cost 20 to 85 % there in the figures measured (figure pending re-check)"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Re-roll an unrolled loop where the unrolled form spills

## Symptom it fixes

A hot shader spills registers because a loop was unrolled in the source, keeping every iteration's values live.

## What it is suited for

Shaders where the emitted MSL contains the loop body repeated many times and the compiled shader spills heavily.

## What it is not suited for, and why

Shaders that do not spill in the unrolled form: re-rolling added loop overhead and lost time there. Judge each shader by its spill, not by how the source looks.

## How to tell which shape you have

1. Rank shaders by spill from shader statistics.
2. In the MSL of the top few, look for a body repeated verbatim.
3. Compare spill and time for the unrolled and re-rolled forms on recorded scenes, with an A/A beside it.

## The change

A source rewrite (not a compiler option): replace the repeated body with a loop over the same body.

## Exactness

Prove per shader: re-rolling can change the order of floating-point operations if the repeated bodies were not identical.

## Data points

**Pending re-check:** the figures come from an offline shader bench that may have rendered a constant reference.

```yaml
- renderer: forward
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: offline shader bench
  bottleneck: [shader-register-pressure]
  change: re-rolled an unrolled loop
  result: "about -57 % where the base form spilled heavily; +20 to +85 % on shaders that did not; A/A: not recorded; runs: not recorded"
  exactness: exact-with-proof
  confidence: pending-recheck   # offline bench: re-check before relying on it
  shape_note: "the gain tracks spill; without spill the loop overhead dominates"
```
