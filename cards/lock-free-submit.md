---
id: lock-free-submit
title: Make the streamed submit path lock-free
renderer: [forward, deferred, tiled, 2d]
hardware: [m2]
bottleneck: [cpu-submit]
effort: renderer-code
exactness: exact
detect:
  tool: spindump, wait-ledger
  threshold: "which thread waits on which lock, per frame"
suited_for: ["CPU-bound frames where a submit lock is the wait"]
not_suited_for: ["frames paced by another thread"]
status: measured
links: [tools/README.md#apple, cards/README.md]
---

# Make the streamed submit path lock-free

## Symptom it fixes

The application's submitting thread waits for a lock held by the thread that translates and encodes the previous submission.

## What it is suited for

Frames whose time sits in a lock wait on the submit path.

## What it is not suited for, and why

- If the pacing thread is the one that waits, removing a lock elsewhere gains nothing.
- Waits can move: on a shared condition variable they rose from near zero to about five a frame after the lock was removed, so check for moved waits.

## How to tell which shape you have

Record a wait ledger: who waits on what, per frame. A lock wait with an idle GPU behind it is the signature.

## The change

Replace the lock with a lock-free structure or a hand-off with one producer and one consumer.

## Exactness

Exact: ordering preserved by construction; test under stress.

## Data points

```yaml
- renderer: forward
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [cpu-submit]
  change: lock-free submit
  result: "removed about 4.4 ms a frame of lock wait; frame time unchanged within noise in both a GPU-bound and a CPU-bound configuration; about 3 M cycles and 2.9 mJ a frame saved; waits on a shared condition variable rose from near zero to about five a frame; A/A: not recorded; runs: not recorded"
  exactness: exact
  confidence: measured
  shape_note: "the wait was not on the critical path; the saving is CPU cycles and energy"
```
