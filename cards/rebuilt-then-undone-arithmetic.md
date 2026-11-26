---
id: rebuilt-then-undone-arithmetic
title: Check the compiled code before writing a rule: rebuilt-then-undone arithmetic
renderer: [forward, deferred, tiled, compute-heavy]
hardware: [m2]
bottleneck: [shader-bound]
effort: desk
exactness: not-applicable
detect:
  tool: shader-statistics, pairbench
  threshold: "arithmetic that is built and then undone, such as `v * w` followed by `/ w`"
suited_for: ["(counter-example card) a pattern the compiler cannot see through is worth a rule; this one it can"]
not_suited_for: ["patterns the compiler already folds under your math mode: a rule changes the source and nothing else"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Check the compiled code before writing a rule: rebuilt-then-undone arithmetic

## Symptom it fixes

Source that looks wasteful: a value is scaled and then divided by the same scale.

## What it is suited for

This card exists as a counter-example. A rule that touched most of a shader set changed almost nothing, because the compiler already folded the pair.

## What it is not suited for, and why

- **The fold is mode-dependent.** On the toy below, fast math returns the input untouched, while relaxed and safe math keep both the multiply and the divide. The "almost nothing gained" result was measured on fast-math builds; under relaxed or safe math the same source-level rule may be worth having. Check the compiled code under **your own** math mode.
- The compiler folds many source-level redundancies; only patterns it cannot see through (carried flags, memory-dependent values, branches) are worth a rule.

## How to tell which shape you have

1. Find the pattern in the emitted MSL.
2. **Check the compiled code first** (registers, spill, instruction count before and after). If it is identical, stop.

## The change

No rule needed under fast math. The toy is a simplification: the real pattern was longer (a product rebuilt, then divided back through a reciprocal with rounding emulation between).

```metal
// toy_undo.metal: the compiler already folds this
float4 undo(float4 v, float w) { return (v * w) / w; }
```

## Exactness

Not applicable: no rewrite.

## Data points

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound (frame time not stated)
  bottleneck: [shader-bound]
  change: a perspective-style rebuild-and-divide folded out at source
  result: "changed about 71 % of fragment shaders for about 0.035 ms a frame; A/A: not recorded; runs: not recorded"
  exactness: not-applicable
  confidence: single-run
  shape_note: "the compiler already folded it under fast math; the lesson is to check compiled code under your own math mode before writing a rule; measurement method not re-checked"
```
