---
id: traffic-trims
title: Trim renderer-added loads, stores and copies
renderer: [forward, deferred, tiled, visibility-buffer]
hardware: [m2]
bottleneck: [bandwidth]
effort: renderer-code
exactness: exact-with-proof
detect:
  tool: pass-dump, mst-counters
  threshold: "renderer-added copies and clears counted in the pass dump, and the bandwidth share"
suited_for: ["bandwidth-bound frames: G-buffer heavy, large multiple render targets, high resolution"]
not_suited_for: ["frames that are not bandwidth-bound"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Trim renderer-added loads, stores and copies

## Symptom it fixes

Copies, clears and loads that the app did not ask for, and extra traffic at pass boundaries.

## What it is suited for

Frames where a counter capture shows bandwidth as a major share of the limiters and the pass dump shows renderer-added copies.

## What it is not suited for, and why

- On frames that are not bandwidth-bound, trimming traffic does nothing.
- Boundaries often hide behind neighbouring work: bench the boundary beside real neighbours.

## How to tell which shape you have

Counters: bandwidth share. Pass dump: count renderer-added work. Both need to be material for the card to be worth pursuing.

## The change

Remove copies and clears the app did not need; replace loads with dont-care where contents are overwritten.

## Exactness

Exact when no later pass reads the removed data.

## Data points

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound (frame time not stated)
  bottleneck: [bandwidth]
  change: traffic trims considered
  result: "renderer-added work was 2.4 % of the frame; the frame was not bandwidth-bound: no case; A/A: not recorded; runs: not recorded"
  exactness: not-applicable
  confidence: measured
  shape_note: "low bandwidth share and small renderer-added work"
```
