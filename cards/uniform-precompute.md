---
id: uniform-precompute
title: Precompute uniform-only work per draw
renderer: [forward, deferred, tiled, compute-heavy]
hardware: [m2]
bottleneck: [shader-bound]
effort: renderer-code
exactness: exact-with-proof
detect:
  tool: shader-statistics
  threshold: "instruction count of uniform-only expressions in the compiled shader"
suited_for: ["pipelines or compilers that do not hoist uniform-only work"]
not_suited_for: ["Apple's compiler hoisted it in the case measured (not re-checked)"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Precompute uniform-only work per draw

## Symptom it fixes

The same uniform-only arithmetic is redone per fragment or per vertex.

## What it is suited for

Shaders with long uniform-only expression chains (matrix products of constants, derived light parameters) in hot code.

## What it is not suited for, and why

- The Metal compiler hoists much uniform-only work out of the per-fragment path already; in the case measured nothing was left to gain.

## How to tell which shape you have

Count instructions in the compiled shader that depend only on uniforms. A small count rules the card out.

## The change

Compute the value on the CPU (or in a prepass) and pass it as a constant.

## Exactness

Exact up to rounding differences between CPU and GPU arithmetic; check with a pixel diff.

## Data points

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound (frame time not stated)
  bottleneck: [shader-bound]
  change: uniform-only work precomputed on the CPU
  result: "no gain; A/A: not recorded; runs: not recorded"
  exactness: not-applicable
  confidence: not-re-checked
  shape_note: "the compiler hoisted it in the case measured"
```
