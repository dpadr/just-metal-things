# Ordering the work

Measuring tells you whether a change helped. This page is about choosing which change to try next. It describes the order that worked for us; it is one approach, not the only one. The ideas of **masking** (the biggest cost hides the second biggest) and **re-classifying after each change** are the core.

## 1. Confounds

Make sure the measurement stands still before working on the frame.

- **Conditions:** clock, power limit, temperature, free memory, paging, background load, display mode (direct against composited), notifications over a fullscreen app. A confounded run tells you little.
- **The harness itself:** an A/A that differs, a phase effect, a reference that renders a constant frame, a trace that slows the CPU. See [measuring.md](measuring.md).
- **Smoothness:** hitches and stalls count as much as the average. A steady rate beats a higher, uneven one.

## 2. Stalls before throughput

The big discrete events gave us the largest wins:

- Frames far above the median (hundreds of milliseconds, or whole seconds): pipeline compile on the render thread, a lock held across a disk wait, a page-in on a hot path, a GPU wait that never completes.
- Periodic stutter (every N seconds): a timer, a disk sync, a sweep.
- Hangs and watchdogs: a dependency cycle between threads, queues or fences.

Stalls dominate the player's experience and distort every average: a 2-second stall once a minute costs more than a 1 ms per-frame gain can win back, and it corrupts the measurement of that gain.

## 3. The binding constraint, and how it moves

Classify the frame ([START-HERE.md](../START-HERE.md)): CPU-submit-bound, GPU-bound by shader, GPU-bound by bandwidth, serial-stage-bound, idle-bound, memory-bound. Then:

1. **Changes on the binding constraint show; changes away from it look neutral**, whatever they save in isolation.
2. **The constraint moves.** Relieve one limit and the next becomes the limit: once the GPU stops waiting on the CPU, its shaders bind; once the shaders improve, bandwidth or a pacing cap binds. Gains compound while you stay on the moving constraint and flatten at a limit you cannot move (a display refresh, a frame cap, a fixed pass count).
3. **Re-classify after each landed change.** The candidates that come next are different.
4. **Retest "neutral" results behind the old constraint.** A change that did nothing GPU-bound mattered CPU-bound, and the other way round.

## 4. A masking catalogue

Things that hid a real gain in our work (so a change looked "neutral"), and how we unmasked each. Run down this table before concluding that a change does nothing.

| Mask | What it looks like | How to unmask |
|---|---|---|
| Another serializer | Overlap stays near zero however you relax one barrier | Remove the other serializer in a diagnostic build and re-read stage intervals |
| A frame-rate cap or display sync | Frame time does not move; busy time does | Compare busy time and cycles; test uncapped |
| The other processor binds | GPU change, CPU-bound frame (or the reverse) | Test in the regime you ship; read busy against span |
| Governor feedback | Less work, lower clock, same milliseconds | Compare cycles and energy per frame |
| Warm caches | Compile or load cost invisible | Cold-cache run |
| Scene mix | Win in one scene cancelled by a loss in another | Score per scene |
| A/B phase order | One arm always gets the heavy scene | Change phase length or order; read the A/A |
| Memory pressure | GPU win swamped by page-ins | Gate on free memory; measure paging |
| Trace overhead | CPU-side change invisible under a trace | Time CPU effects without a trace attached |
| Hiding behind neighbouring work | A boundary or pass cost vanishes beside other work | Bench the thing beside its real neighbours |
| Compiler already does it | Source rewrite changes nothing in compiled code | Compare compiled statistics under your math mode first |
| Synthetic content | Boundary or traffic cost looks free | Use real content |
| Noise | A 1 % effect on a ±5 % scene | Pairs, A/A, intervals |

## 5. Depth and breadth

- **Go deep where the constraint sits.** Related changes on the binding constraint compound, each uncovering the next. Time spent on the mechanism (why is this shader spilling? what holds this pass?) and on a purpose-built tool pays off before several changes go through.
- **Look wide and cheap after each landed change** to see whether the constraint moved: one counters capture, one stage table, one stall check. If it moved, change where you dig.
- **Spreading effort across many small candidates** while the constraint sits elsewhere gives a string of neutral results whose sum is neutral too.
- **Record a masked candidate** with its mask named and come back once the mask is removed.
- **Run the cheap detection tests first.** Every card has one ([cards](../cards/README.md)); build only what survives.
- **Record negatives as data points** with their mask named: they help the next person with a different frame.

## 6. An illustration (toy numbers)

A GPU-bound frame, 22 ms:

1. Conditions settled; A/A spread 0.15 ms; no stalls found. (Confounds, stalls.)
2. Classification: fragment-bound, a few shaders at the register ceiling and spilling. (Binding constraint.)
3. Shader changes on those few shaders: 22 to 20.5 ms. Re-classify: vertex work now shows no overlap with fragment work. (Constraint moved.)
4. A diagnostic build shows overlap returns when a broad barrier option is removed: scope the barrier. 20.5 to 20.0 ms. Re-classify: the frame is near a pacing cap. (Constraint moved again.)
5. Cycles and energy per frame are now the measure of gain; frame time no longer moves. (A mask: the cap.)

None of the numbers are from a real application. The shape is the point: confounds, stalls, constraint, re-classify, repeat.
