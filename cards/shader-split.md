---
id: shader-split
title: Split a shader into two passes where the register peak spans separable halves
renderer: [forward, deferred, tiled]
hardware: [m2]
bottleneck: [shader-register-pressure]
effort: renderer-code
exactness: exact-with-proof
detect:
  tool: shader-statistics
  threshold: "where the register peak sits in the listing"
suited_for: ["shaders whose register peak is spread across two separable halves"]
not_suited_for: ["shaders whose peak sits inside one loop"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Split a shader into two passes where the register peak spans separable halves

## Symptom it fixes

A shader sits at the register ceiling or spills because two independent halves are live at once.

## What it is suited for

Material or lighting shaders with a clear split (for example surface evaluation, then a light loop) whose halves share little live state.

## What it is not suited for, and why

- If the peak is inside one loop, splitting does not lower it.
- A split costs a pass boundary plus the memory traffic for the intermediate values.

## How to tell which shape you have

In the compiled listing, find where the register peak is. If it falls inside one loop, rule the card out.

## The change

Run the first half to an intermediate target, the second half as a second pass reading it.

## Exactness

Exact if the intermediate target holds the values at sufficient precision; prove by pixel diff.

## Data points

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound (frame time not stated)
  bottleneck: [shader-register-pressure]
  change: split considered, not applied
  result: "no gain available; A/A: not recorded; runs: not recorded"
  exactness: not-applicable
  confidence: not-re-checked
  shape_note: "the register peak sat inside one loop, so splitting could not lower it"
```
