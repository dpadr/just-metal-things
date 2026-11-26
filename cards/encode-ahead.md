---
id: encode-ahead
title: Encode ahead while the first passes of the frame wait
renderer: [forward, deferred, tiled]
hardware: [m2]
bottleneck: [idle-at-frame-start, cpu-submit]
effort: renderer-code
exactness: exact-with-proof
detect:
  tool: commit-feedback, mst
  threshold: "a gap at the start of each frame with the GPU idle while the CPU prepares the first passes"
suited_for: ["idle at frame start while the CPU prepares the first passes"]
not_suited_for: ["engines whose application writes race the early encode"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Encode ahead while the first passes of the frame wait

## Symptom it fixes

The GPU starts a frame late because the first passes are encoded only when the frame begins.

## What it is suited for

Frames with a measurable GPU-idle gap before the first pass, where the work could be translated or encoded earlier.

## What it is not suited for, and why

- If the app can still write the data an early encode depends on, the early encode is wrong: count writes during the hold.
- **A stop in the renderer that blocks the encoder while waiting for a CPU-set gate can deadlock in principle** when the app's path to the gate depends on the encoder doing other work; this was not observed in the scenes probed (no submission arrived while the gate was held). Count submissions during the hold, and do not let anything that waits on application progress hold the encoder.

## How to tell which shape you have

1. Measure the gap between the previous frame's end and the first pass start, with the GPU idle.
2. Count how many writes happen to the data the early passes depend on between early encode and use.

## The change

Encode the next frame's early passes while the previous frame is still waiting, and commit them in a way that keeps the original order (design under test).

## Exactness

Exact only if no write races the early encode; prove by counting writes and a pixel diff.

## Data points

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound
  bottleneck: [idle-at-frame-start]
  change: measurement of the frame-start gap only
  result: "about 1.1 to 1.3 ms a frame of GPU idle before the first pass; A/A: not recorded; runs: not recorded"
  exactness: not-applicable
  confidence: measured
  shape_note: "the gap is measured; it is the size of what encode-ahead targets"
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound
  bottleneck: [idle-at-frame-start]
  change: encode-ahead (spec; first version reworked, second under test)
  result: "gain not measured; A/A: not recorded; runs: not recorded"
  exactness: not-applicable
  confidence: desk-estimate
  shape_note: "the gain depends on how much of the gap can be filled; not yet measured"
```
