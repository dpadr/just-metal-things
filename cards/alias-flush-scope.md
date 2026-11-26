---
id: alias-flush-scope
title: Scope the alias flush so one barrier does not serialize every stage
renderer: [forward, deferred, tiled, mesh-heavy]
hardware: [m2]
bottleneck: [serial-stages]
effort: renderer-code
exactness: exact-with-proof   # exact by design; not yet shown in game
detect:
  tool: mst, stage-reader
  threshold: "vertex-while-fragment overlap near zero in a GPU-bound frame; at most about a quarter of relaxed passes would still need the flush"
suited_for: ["apps that switch alias visibility on for every consumer barrier once any aliased resource exists, in frames with vertex-heavy passes that could hide under earlier fragment work"]
not_suited_for: ["frames with no aliased resources", "frames where the passes that truly need the flush are the ones that follow heavy fragment work", "frames limited by something else"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Scope the alias flush

## Symptom it fixes

A GPU-bound frame whose vertex work never runs beside the previous pass's fragment work, even though the passes are independent and relaxed barriers are in place.

## What it is suited for

- Metal 4 apps that use **aliased memory** (transient targets sharing a heap) and, once any aliased resource exists, apply `ResourceAlias` visibility on **every** consumer barrier in the app.
- Vertex-heavy passes (shadow cascades, depth-only) that could hide under the fragment work of the pass before them.

## What it is not suited for, and why

- No aliased resources: there is no flush to scope.
- Frames already limited by something else (a single long pass, bandwidth). Overlap only helps when two different stages have work.
- Frames where the passes that really need the flush are the ones that follow heavy fragment work: one alias entry barrier removes that pass's overlap, so scoping recovers less.
- Other serializers in the frame: if something else also serializes the stages, removing this one shows nothing. Fix them together and A/B the set.

## How to tell which shape you have

1. Take a Metal System Trace with labelled encoders and read the stage intervals ([stage-reader](../tools/README.md)).
2. Measure how much of a later pass's **vertex time runs beside an earlier pass's fragment time**. Near zero in a GPU-bound frame with independent passes is the signature.
3. **Cheap confirmation, diagnostic build only:** drop the alias option from the consumer barriers and re-read the stage intervals. If overlap appears, this card is your cause. That build is not exact; use it for the trace and nothing else.
4. Count, per frame, the relaxed passes that have an attachment or a sampled texture on memory a *different resource wrote since the last flush*. In one measured frame that was about 9 to 10 % of relaxed passes (roughly half of them from the conservative cannot-enumerate case). If more than about a quarter would still flush, expect a thin gain.
5. Count **Metal-level** sharing, not source-level addresses: two logical textures at one address in the source engine are not necessarily two Metal resources over one memory range, and counting by source address over-counts.

## The change

What the traced bench showed: a consumer barrier with alias visibility removed **all** vertex/fragment overlap whether it named all stages or only fragment, dispatch and blit; the same barrier with *device* visibility kept the overlap (33 % against 32 %). So it is the **visibility option, not the stage filter**; narrowing the stages does not help.

Two forms:

- **Option A, scoped consumer flush (measured in a frame).** Keep the flush on the consumer side, but only on passes that touch memory a different resource wrote since the last flush: at pass entry for its attachments, and before a draw for a texture it samples (where the API documentation says a consumer barrier belongs). All other relaxed passes get no entry barrier (or one with device visibility).
- **Option B, producer-end flush (bench only).** Put the alias option on the end barrier of the pass that wrote the aliased memory. It kept the overlap in a traced bench but was never built into a frame, and it has costs: about 0.012 ms an encoder in the bench (not checked against an A/A), and roughly 100 KB of command-allocator memory per encoder in one engine's earlier measurement, which is why that engine had moved the flush to the consumer side.

Open: platform guidance describes alias visibility as meant for several addresses mapping the same memory *at the same time*, and says reused placement-heap ranges need only device visibility. If that applies to textures sharing a heap offset whose contents do not carry over, the flush might not need the alias option there at all. Not verified.

## Exactness

**Exact by construction if every alias source is covered; the proof is outstanding.** One picture check could not decide, because the scene was not repeatable frame to frame (the unchanged build differed from its own repeat as much as from the changed one). The list of what counts as aliased memory has to include, since missing one is the failure mode:

- several textures placed at one offset of a heap;
- textures created over a buffer's bytes;
- overlapping buffers over one memory range;
- writers that are not attachments (a draw whose shader writes a storage image or storage buffer).

Where the reader cannot be enumerated (textures reached through handles or pools), flush conservatively. Then compare images over recorded scenes against an A/A floor.

## Data points

```yaml
- renderer: synthetic-bench
  shaders: native
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [serial-stages]
  change: barrier forms compared on independent passes
  result: "vertex-beside-fragment 32 to 40 % of vertex time with no alias flush or with a device-visibility consumer barrier; 0 % with an alias-visibility consumer barrier on every pass; 40 % with the alias option on the end barrier and no entry barrier; with the alias entry barrier on one pass in five, that pass lost its overlap and the frame cost 0.28 ms more; A/A: not recorded; runs: not recorded"
  exactness: exact
  confidence: bench-only
  shape_note: "synthetic content; shows which barrier option removes the overlap, not what a real frame gains"
- renderer: synthetic-bench
  shaders: native
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [serial-stages]
  change: a full all-stages entry barrier against a relaxed end barrier on one pair of passes
  result: "0.35 ms; A/A: not recorded; runs: not recorded"
  exactness: exact
  confidence: bench-only
  shape_note: "a different bench from the one above; do not combine the two"
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: about 20 to 22 ms, GPU-bound
  bottleneck: [serial-stages]
  change: option A, scoped consumer flush; in-run A/B in ABBA order, 16 pairs; no A/A on the same build
  result: "scene 1 (parked camera, clock near maximum, power-limited 1 %): GPU span p50 -0.58 ms (-2.6 %), frame p50 -0.80 ms (-3.6 %), tight interval, submit CPU flat. Scene 2 (walking route, power-limited 61 % of the run): GPU span p50 -0.80 ms, frame p50 -1.02 ms, but the interval is as wide as an A/A's on that route: suggestive only"
  exactness: exact-with-proof
  confidence: single-run
  shape_note: "busy time and energy per arm not read; exactness proof outstanding (see above)"
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound (frame time not stated)
  bottleneck: [serial-stages]
  change: earlier diagnostic build that scoped only one kind of aliasing
  result: "0.02 to 0.57 ms a frame of recovered vertex-beside-fragment overlap at one scene, one traced run a side; A/A: not recorded; runs: not recorded"
  exactness: approximate
  confidence: single-run
  shape_note: "weaker than the A/B above; kept because it shows the size of the traced effect for a partial scope"
- renderer: forward
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound
  bottleneck: [serial-stages]
  change: census of relaxed passes that would still need a flush (counters from the application, two scenes)
  result: "about 9 to 10 % of relaxed passes, roughly half of them from the conservative cannot-enumerate case; A/A: not applicable; runs: 2 scenes"
  exactness: not-applicable
  confidence: measured
  shape_note: "the share that must keep a flush bounds the gain; counted at Metal-level sharing, not source addresses"
```
