---
id: native-fp16
title: Use native half arithmetic in hot code
renderer: [forward, deferred, tiled, compute-heavy]
hardware: [m2]
bottleneck: [shader-bound]
effort: shader-code
exactness: approximate
detect:
  tool: shader-statistics
  threshold: "a census of half arithmetic in the hot shader set"
suited_for: ["hot shaders that do real half arithmetic"]
not_suited_for: ["half used only as storage"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Use native half arithmetic in hot code

## Symptom it fixes

Hot arithmetic runs in `float` where `half` would do.

## What it is suited for

Hot shaders whose arithmetic is done in `float` but whose precision needs fit `half`.

## What it is not suited for, and why

- Where `half` is only a storage format, the conversions remain.
- Precision differences change pixels; prove acceptability.

## How to tell which shape you have

Census the half arithmetic in the hot set. If it is rare, rule the card out.

## The change

Declare the arithmetic in `half` where precision allows; see [half-widened-and-repacked](half-widened-and-repacked.md) for the emulation shape and the rounding facts (add, subtract and multiply are exact when widened; fused multiply-add is the open case).

## Exactness

Approximate unless the arithmetic is shown to round the same way.

## Data points

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound (frame time not stated)
  bottleneck: [shader-bound]
  change: census only
  result: "closed: half arithmetic was confined to one component that the app replaces; A/A: not recorded; runs: not recorded"
  exactness: not-applicable
  confidence: not-re-checked
  shape_note: "nothing in the hot set to convert"
```
