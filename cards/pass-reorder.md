---
id: pass-reorder
title: Reorder passes to put vertex-heavy work behind fragment-heavy work
renderer: [forward, deferred, tiled, compute-heavy]
hardware: [m2]
bottleneck: [serial-stages]
effort: renderer-code
exactness: exact-with-proof
detect:
  tool: pass-dump, stage-reader
  threshold: "vertex time per pass, and a legal window from the frame map"
suited_for: ["a vertex-heavy pass (shadows, depth-only) that can legally sit behind a fragment-heavy one"]
not_suited_for: ["frames with no vertex-heavy pass, or whose only legal slot is between two heavy passes"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Reorder passes to put vertex-heavy work behind fragment-heavy work

## Symptom it fixes

A vertex-heavy pass sits where no fragment work is running beside it.

## What it is suited for

Frames where the frame map shows a vertex-heavy pass can move without breaking a dependency.

## What it is not suited for, and why

- A reorder across a true dependency is a bug: use the frame map to find legal windows.
- The gain is the overlap you can create: if the stage work is already overlapped, there is none.

## How to tell which shape you have

1. Build the frame map ([START-HERE](../START-HERE.md)).
2. Mark each pass's vertex and fragment share.
3. Stage times from a trace need to include unlabelled mesh-stage work, or the vertex share is badly under-counted (by a factor of about 2.5 in one traced frame on M2 until corrected).
4. List legal windows for moving a vertex-heavy pass behind a fragment-heavy one. No window, rule the card out.

## The change

Submit the vertex-heavy pass later in the same command stream, keeping all dependencies.

## Exactness

Exact if the order respects every dependency in the frame map.

## Data points

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [serial-stages]
  change: pass reorder inside legal windows
  result: "0.08 ms at best; A/A: not recorded; runs: not recorded"
  exactness: exact
  confidence: desk-estimate
  shape_note: "desk bound (trace stage times multiplied by bench shares), not a frame measurement; the vertex-heavy pass's only legal slot was between two fragment-heavy passes"
- renderer: synthetic-bench
  shaders: native
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [serial-stages]
  change: a vertex-heavy pass encoded after, before and between fragment-heavy passes
  result: "the vertex-heavy pass hid 44 to 45 % of itself after a fragment-heavy pass, 15 to 18 % before one, 4 to 10 % between two, and nothing under full barriers; A/A: not recorded; runs: not recorded"
  exactness: exact
  confidence: bench-only
  shape_note: "prices any reorder: the slot matters more than the move"
```
