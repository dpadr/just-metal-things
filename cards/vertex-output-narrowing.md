---
id: vertex-output-narrowing
title: Narrow vertex outputs to the components a fragment function reads
renderer: [forward, deferred, tiled, mesh-heavy]
hardware: [m2]
bottleneck: [vertex-bound, bandwidth]
effort: renderer-code
exactness: exact-with-proof
detect:
  tool: shader-statistics, pass-dump
  threshold: "vertex outputs written as `float4` while paired fragment functions read fewer components"
suited_for: ["vertex-heavy passes whose outputs carry many unread components"]
not_suited_for: ["mesh-stage outputs (the exception)", "passes that are not vertex- or tiler-bound"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Narrow vertex outputs to the components a fragment function reads

## Symptom it fixes

Bytes per vertex written to the tiler, and the bytes each unread component adds (an interpolation cost is plausible but not measured).

## What it is suited for

Vertex-heavy passes (shadow cascades, depth-only passes with many varyings; a depth-only pass has no fragment reads at all, the extreme case) where the vertex function writes full `float4` for every interface location regardless of use.

## What it is not suited for, and why

- **Mesh stages:** mesh-fed fragment functions are outside what was done here, and a mismatch there fails badly (two separate facts: a pipeline whose fragment input the mesh stage does not declare, by name or type, was seen to kill the compiler service instead of returning a link error, filing status unconfirmed; and mesh-stage outputs are listed as an exception to this technique). Validate the pair before compiling.
- Passes limited by something else will not show it.

## How to tell which shape you have

1. List, per vertex function, the components written.
2. List, per paired fragment function, the components read.
3. Count the gap, weighted by how many vertices the pass processes. A large gap in a vertex-heavy pass is the candidate.

## The change

Narrow each output to the union of components read by any paired fragment function. The change is per pipeline pair: one vertex function paired with several fragment functions needs the union of what they read, or one variant per pair, and both sides' declarations must change together. Narrowing components only keeps it exact; changing `float` to `half` changes interpolation precision and is a different, approximate change.

```metal
// toy_varying_before.metal
struct VOutBefore { float4 pos [[position]]; float4 uv; float4 tint; };
// toy_varying_after.metal (fragment reads uv.xy and tint.x only)
struct VOutAfter  { float4 pos [[position]]; float2 uv; float tint; };
```

## Exactness

Exact when no paired fragment function reads a dropped component, for components-only narrowing.

## Data points

Evidence of shape, without a timing:

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not applicable (census)
  frame: not applicable (census of vertex outputs against fragment reads)
  bottleneck: [vertex-bound]
  change: census only
  result: "in one application's hot set about a third of user varying components were read by no paired fragment function; no timing exists; A/A: not recorded; runs: not recorded"
  exactness: not-applicable
  confidence: measured
  shape_note: "a census of how large the gap is, not a measured gain"
```
