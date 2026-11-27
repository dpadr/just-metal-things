---
id: short-kebab-case-id
title: One-line title
renderer: [forward, deferred, tiled, visibility-buffer, mesh-heavy, compute-heavy, 2d]
hardware: [m2]
bottleneck: [shader-register-pressure]
effort: desk            # desk | bench | renderer-code | shader-code (see cards/README.md)
exactness: exact        # exact | exact-with-proof | approximate
detect:
  tool: tool-id-from-tools-readme
  threshold: "the measurement and number that admits this card"
suited_for: ["shape where it pays"]
not_suited_for: ["shape where it does not, and why"]
status: open            # measured | bench-only | open (see cards/README.md)
links: []
---

# Title

## Symptom it fixes

## What it is suited for

## What it is not suited for, and why

(Cautions go here, not in a separate list of failures.)

## How to tell which shape you have

(The measurement, the tool, the threshold, and what rules the card out.)

## The change

(Toy code only, written for this page.)

## Exactness

## Data points

```yaml
- renderer: forward+
  shaders: translated | native
  hardware: M2-class Mac
  resolution: not stated
  frame: ~25 ms, GPU-bound
  bottleneck: [shader-register-pressure]
  change: the technique as applied, in one line
  result: number with unit, A/A spread, runs
  exactness: exact | exact-with-proof | approximate | not-applicable
  confidence: measured | bench-only | single-run | desk-estimate | not-re-checked | pending-recheck | bench-constant-reference-excluded | bench-validated
  shape_note: why it paid or did not, in terms of shape
```
