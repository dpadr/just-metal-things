---
id: relaxed-barriers-stage-overlap
title: Relax barriers so independent stages overlap
renderer: [forward, deferred, tiled, mesh-heavy, compute-heavy]
hardware: [m2]
bottleneck: [serial-stages]
effort: renderer-code
exactness: exact-with-proof
detect:
  tool: mst, stage-reader
  threshold: "vertex time of a pass runs beside the previous pass's fragment time in near-zero fraction in a GPU-bound frame"
suited_for: ["many passes, with vertex work worth hiding under fragment work"]
not_suited_for: ["frames serialized for another reason (see alias-flush-scope)", "one big pass"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Relax barriers so independent stages overlap

## Symptom it fixes

The GPU idles one stage while another finishes, at pass boundaries that need no such wait.

## What it is suited for

Frames with many passes where later passes' vertex work could run while earlier fragment work finishes (shadow cascades, depth-only passes, small full-screen passes).

## What it is not suited for, and why

- If something else serializes the stages (a broad alias flush, full barriers), relaxing these shows nothing: [alias-flush-scope](alias-flush-scope.md).
- A full entry barrier on one pass removes the overlap for that pass only, so check pass by pass.
- **In a real frame, forcing full barriers everywhere changed nothing**; that is consistent with another barrier already serializing every pass (an inference, made later). That is the trap this card shares with [alias-flush-scope](alias-flush-scope.md).
- Correctness: a barrier that is too relaxed produces races. Derive the minimum barrier from the frame map (and from the source renderer's own ordering commands where a translation layer has them), not from guesswork.

## How to tell which shape you have

1. Read stage intervals from a trace with labelled encoders ([stage-reader](../tools/README.md)).
2. Measure vertex-while-fragment overlap between consecutive passes. Near zero in a GPU-bound frame with independent passes is the signature.
3. From the frame map, list the true producer/consumer pairs; every other pair can be relaxed.

## The change

Replace full entry barriers with the narrowest barriers the frame map supports. The relaxed form that was described: a pass ends with a barrier from its own vertex and fragment stages to later fragment, dispatch and blit stages, leaving later vertex stages free; compute, copy and upload encoders kept full barriers, and the pass after one of them took a full barrier. Put the barrier on the end of the producer where the API allows. See Apple's synchronization guidance for the API forms ([tools](../tools/README.md#apples-game-porting-toolkit-skills)).

## Exactness

Exact if every real dependency still has a barrier. Prove by frame-map review and a pixel diff over recorded scenes.

## Data points

```yaml
- renderer: synthetic-bench
  shaders: native
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [serial-stages]
  change: full entry barriers everywhere against relaxed barriers
  result: "vertex-beside-fragment 0 % with full entry barriers against 32 to 40 % relaxed; the full-barrier form cost roughly a fifth of that synthetic frame; A/A: not recorded; runs: not recorded"
  exactness: exact
  confidence: bench-only
  shape_note: "synthetic frame; shows what barrier form allows overlap"
- renderer: synthetic-bench
  shaders: native
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [serial-stages]
  change: full all-stages entry barrier against a relaxed end barrier on one pair of passes
  result: "0.35 ms; A/A: not recorded; runs: not recorded"
  exactness: exact
  confidence: bench-only
  shape_note: "a different bench from the one above; not a frame result"
```
