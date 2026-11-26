---
id: second-queue-render-routing
title: Route independent render work to a second queue
renderer: [forward, deferred, tiled, compute-heavy]
hardware: [m2]
bottleneck: [serial-stages, gpu-concurrency]
effort: renderer-code
exactness: exact-with-proof
detect:
  tool: boundarybench, mst
  threshold: "independent render work with no same-frame inputs from the other queue, and a stall test before any A/B"
suited_for: ["independent render work (for example shadow cascades) with no same-frame inputs from elsewhere"]
not_suited_for: ["work that must wait on the other queue within the frame"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Route independent render work to a second queue

## Symptom it fixes

Independent GPU work runs one after another on one queue.

## What it is suited for

Frames with a substantial pass that depends on nothing from the same frame (a shadow pass), or compute chains that can run beside rendering.

## What it is not suited for, and why

- **A render command buffer on a second queue that waits on the first queue's in-flight work stalled for about 4 seconds, several times a run, recovering each time, reproducibly on one build including under a trace.** About 72 synthetic scenarios and 240 rounds with real pipelines and draws (clear-only and with real draws, both wait directions) did not reproduce it, so there is no reduced case. Suspected Apple bug; run a stall test long enough to see it before any A/B.
- Frame capture of a two-queue app hung inside the captured frame in our tests: plan profiling accordingly.
- A cross-queue dependency is a race unless ordered; the frame map is the oracle.

## How to tell which shape you have

1. Frame map: find work with no same-frame inputs from the rest.
2. Estimate hidden time in a bench.
3. Run a long stall test (thousands of routed passes) before any A/B; a stall once in hundreds or thousands is what to look for.

## The change

Create a second queue; route the independent work; order cross-queue dependencies with events. Present results to the first queue with the narrowest correct wait.

## Exactness

Exact if every cross-queue dependency is ordered; prove with the frame map and a pixel diff. Check for races under forced reordering.

## Data points

```yaml
- renderer: synthetic-bench
  shaders: native
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [gpu-concurrency]
  change: a shadow-like pass on a second queue
  result: "26 to 105 % of the pass hidden (a difference of medians: the value above 100 % means the pair finished slightly faster than the other work alone): beside a saturating pass and beside a chain of tiny passes; A/A: not recorded; runs: not recorded"
  exactness: exact
  confidence: bench-only
  shape_note: "synthetic content; hidden time depends on how much other work exists"
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound (frame time not stated)
  bottleneck: [gpu-concurrency]
  change: render work routed to the second queue
  result: "stopped: the GPU stalled about 4 s several times a run, recovering each time; A/A: not recorded; runs: not recorded"
  exactness: not-applicable
  confidence: measured
  shape_note: "a render command buffer waiting on the other queue's in-flight work; reproducible on one build, including under a trace"
```
