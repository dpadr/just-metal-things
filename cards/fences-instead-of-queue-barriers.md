---
id: fences-instead-of-queue-barriers
title: Use fences instead of queue barriers for a producer-consumer pair
renderer: [forward, deferred, tiled, compute-heavy]
hardware: [m2]
bottleneck: [serial-stages]
effort: renderer-code
exactness: exact-with-proof
detect:
  tool: boundarybench, mst
  threshold: "two producers and one consumer with nothing between, versus long spans where every pass in between would need a fence"
suited_for: ["two producers and one consumer with nothing between them"]
not_suited_for: ["long spans where every intervening pass would need its own fence"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Use fences instead of queue barriers for a producer-consumer pair

## Symptom it fixes

A queue barrier waits on more than the real dependency needs.

## What it is suited for

Short, well-defined producer-consumer relations that cross passes in flight.

## What it is not suited for, and why

- Structural, not measured: a producer queue barrier on any pass in between also orders the earlier work, so every pass from producer to consumer has to move to fences. In one frame that was dozens of passes for at most about a tenth of a millisecond.
- Tested only inside one command buffer on one queue.
- Fences are not obviously better than a well-scoped relaxed barrier: in the bench the share hidden was 23 % with fences only, 19 % with the plain relaxed end barrier and about -1 % with full barriers, under the threshold worth a change.

## How to tell which shape you have

Bench the actual span (several passes, not a single pair) with a trace and compare hidden fragment time per variant.

## The change

Replace the queue barrier with a fence signalled by the producer and waited on by the consumer.

## Exactness

Exact if the fence orders the same dependency; prove with a frame-map review.

## Data points

```yaml
- renderer: synthetic-bench
  shaders: native
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [serial-stages]
  change: fences against a plain relaxed end barrier, for a vertex-heavy depth-only pass beside a saturating fragment pass
  result: "share of the vertex-heavy pass hidden: 23 % with fences only, 19 % with a relaxed end barrier, about -1 % with full barriers; A/A: not recorded; runs: not recorded"
  exactness: exact
  confidence: bench-only
  shape_note: "beside a chain of tiny passes about half hid in every mode, so that case says nothing"
```
