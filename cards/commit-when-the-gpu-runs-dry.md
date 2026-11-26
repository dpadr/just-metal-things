---
id: commit-when-the-gpu-runs-dry
title: Commit when the GPU is about to run dry
renderer: [forward, deferred, tiled, 2d]
hardware: [m2]
bottleneck: [idle-at-seams]
effort: renderer-code
exactness: exact
detect:
  tool: commit-feedback, mst
  threshold: "gaps at commit boundaries with work already encoded but not yet committed"
suited_for: ["idle at seams with encoded work not yet committed"]
not_suited_for: ["CPU-bound frames with nothing waiting"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Commit when the GPU is about to run dry

## Symptom it fixes

The GPU waits at a seam while work sits encoded on the CPU.

## What it is suited for

Frames where commits happen at fixed points, leaving the GPU idle just before a commit.

## What it is not suited for, and why

- A cut inside a pass has no early-commit form.
- If the CPU has nothing finished to commit, commit timing cannot help: that is CPU-bound.

## How to tell which shape you have

Find gaps in the trace that sit at commit boundaries while work is pending on the CPU side.

## The change

Commit as soon as the GPU is about to idle, not at a fixed point, within the constraints of pass boundaries.

## Exactness

Exact: the same work in the same order.

## Data points

A detection data point of shape; no gain was measured.

```yaml
- renderer: forward
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [idle-at-seams]
  change: detection only
  result: "about 1 ms a frame of GPU idle sat at seams with encoded work not yet committed, because the cut was skipped while an earlier segment was in flight; A/A: not recorded; runs: not recorded"
  exactness: not-applicable
  confidence: desk-estimate
  shape_note: "no gain measured"
```
