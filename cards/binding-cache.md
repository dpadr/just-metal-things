---
id: binding-cache
title: Cache resource bindings to avoid repeated set calls
renderer: [forward, deferred, tiled, compute-heavy, 2d]
hardware: [m2]
bottleneck: [cpu-submit]
effort: renderer-code
exactness: exact
detect:
  tool: commit-feedback, spindump
  threshold: "how many times per frame the same binding is set, and the cost of one call"
suited_for: ["engines whose binding calls are expensive"]
not_suited_for: ["Metal 4 argument tables, where a call costs nanoseconds"]
status: bench-only
links: [tools/README.md#apple, cards/README.md]
---

# Cache resource bindings to avoid repeated set calls

## Symptom it fixes

Many repeated binding calls on the encode path.

## What it is suited for

Engines on APIs where each binding call is costly.

## What it is not suited for, and why

- With argument tables a call is about 2.4 ns (from a separate measurement, not independently verified), so thousands of repeats cost microseconds.

## How to tell which shape you have

Time one call and count repeats per frame. Multiply: if the product is microseconds, rule the card out.

## The change

Skip a binding call when the same value is already bound.

## Exactness

Exact.

## Data points

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound (frame time not stated)
  bottleneck: [cpu-submit]
  change: binding cache considered, not built
  result: "2,500 repeats a frame at 2.4 ns is about 6 us: no case; A/A: not recorded; runs: not recorded"
  exactness: not-applicable
  confidence: not-re-checked   # the call cost is from a separate bench, not independently verified here
  shape_note: "cheap calls make a cache pointless"
```
