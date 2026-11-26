---
id: render-area-and-dontcare-actions
title: Trim traffic with a render area and dont-care load/store actions
renderer: [forward, deferred, tiled]
hardware: [m2]
bottleneck: [bandwidth, boundary-bound]
effort: renderer-code
exactness: exact-with-proof
detect:
  tool: pass-dump, mst-counters
  threshold: "large targets with real content outside the drawn area, or loads/stores of data nothing reads"
suited_for: ["large targets where much of the area is never drawn or never read"]
not_suited_for: ["targets whose untouched tiles are already cheap"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Trim traffic with a render area and dont-care load/store actions

## Symptom it fixes

Load and store of attachment data that is cleared, overwritten or never read.

## What it is suited for

Passes over large targets with a small drawn area, or attachments whose old contents are overwritten.

## What it is not suited for, and why

- On a tile-based GPU, untouched tiles may be cheap already; trimming them gains nothing.
- A wrong dont-care on an attachment that is read later is a correctness bug: prove with the frame map.

## How to tell which shape you have

1. In the pass dump, list load and store actions per attachment.
2. Check which loads are overwritten before being read, and which stores are never read.
3. Counters: is bandwidth a significant share of the limiters? If not, rule the card out.

## The change

Set dont-care where contents are not needed. Metal has no arbitrary render-area rectangle: the pass descriptor can constrain the render target to a width and height from the origin, and a scissor does not limit load or store.

## Exactness

Exact when no later pass reads the trimmed data.

## Data points

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [bandwidth]
  change: render area and dont-care actions considered
  result: "no gain reported; A/A: not recorded; runs: not recorded"
  exactness: not-applicable
  confidence: not-re-checked
  shape_note: "details not re-checked"
```
