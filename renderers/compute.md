# Compute-heavy and GPU-driven

**State: partial.**

## What was seen

- Compute ran beside vertex or fragment work for about 1 ms a frame in traces of one build that used a second queue (a single trace, not attributed to the queue); in a synthetic bench a compute chain was almost entirely hidden. See [second-queue-render-routing](../cards/second-queue-render-routing.md) (including the stall found when a render buffer on the second queue waited on the first).
- Compute work in the graphics stream often sits where it does by accident, not by the app's real dependencies. Regrouping by true dependencies (from the [frame map](../templates/frame-map.md)) would cut compute/render switches; the gain is estimated, not measured here.
- Occupancy hints (`threadGroupSizeIsMultipleOfThreadExecutionWidth` and friends) are listed but **not measured**: **[placeholder]**.

## Cards to read first

[second-queue-render-routing](../cards/second-queue-render-routing.md), [relaxed-barriers-stage-overlap](../cards/relaxed-barriers-stage-overlap.md), [fences-instead-of-queue-barriers](../cards/fences-instead-of-queue-barriers.md), [pass-reorder](../cards/pass-reorder.md).
