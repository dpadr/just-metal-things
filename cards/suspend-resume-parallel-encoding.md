---
id: suspend-resume-parallel-encoding
title: Encode one long pass on several threads with suspend and resume
renderer: [forward, deferred, tiled, 2d]
hardware: [m2]
bottleneck: [cpu-submit]
effort: renderer-code
exactness: exact
detect:
  tool: commit-feedback, spindump
  threshold: "draws per pass against encode time on the submit thread"
suited_for: ["a pass with many draws whose encoding time sits on one thread"]
not_suited_for: ["an early-commit cut inside the pass (all buffers go in one commit)"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Encode one long pass on several threads with suspend and resume

## Symptom it fixes

One thread encodes a long pass while the others idle.

## What it is suited for

CPU-bound frames whose submit thread is the long pole and whose pass has many independent draws.

## What it is not suited for, and why

- Platform rules: middle buffers carry both the suspend and resume options; no compute or blit encoder may sit between the parts; the parts share one residency-set limit.
- All command buffers of the pass must go in one commit; a cut inside the pass has no early-commit form, so commit timing is constrained.
- The CPU side of the technique has not been measured here.

## How to tell which shape you have

Measure the time the submit thread spends encoding the largest pass against the frame interval. If the pass is a small share, rule the card out.

## The change

Split the pass into parts, encode each on its own thread into its own command buffer, with suspend on all but the last and resume on all but the first; commit all in order.

## Exactness

Exact: the same draws in the same order.

## Data points

```yaml
- renderer: synthetic-bench
  shaders: native
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [cpu-submit]
  change: one pass across two command buffers
  result: "GPU cost +0.003, +0.011 and +0.001 ms at about 650, 60 and 6 draws; A/A: not recorded; runs: not recorded"
  exactness: exact
  confidence: bench-only
  shape_note: "one very large target, GPU time only; the CPU gain was not measured"
```
