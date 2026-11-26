---
id: hsr-safe-shaders
title: Keep fragment shaders eligible for hidden-surface removal
renderer: [forward, deferred, visibility-buffer]
hardware: [m2]
bottleneck: [fragment-overdraw, shader-bound]
effort: shader-code
exactness: exact-with-proof
detect:
  tool: overdraw-bench, pass-dump
  threshold: "measurable overdraw, no depth pre-pass, and fragment shaders that contain a device store, a discard or a depth write"
suited_for: ["renderers with overdraw and no depth pre-pass, whose fragment shaders contain stores, discards or depth writes"]
not_suited_for: ["a depth pre-pass already culls hidden fragments before the shaded pass"]
status: bench-only
links: [tools/README.md#apple, cards/README.md]
---

# Keep fragment shaders eligible for hidden-surface removal

## Symptom it fixes

Fragment time rises with overdraw even though the GPU's tile-based hardware should skip hidden fragments.

## What it is suited for

- Renderers drawing opaque geometry **without a depth pre-pass**, where the hardware's deferred hidden-surface removal (HSR) is the only culling.
- Shaders that, to the hardware, have **side effects** or change coverage: a store to device memory, `discard_fragment()`, writing depth, alpha-to-coverage. Such shaders force the hardware to run them before it knows they are visible.

## What it is not suited for, and why

- Frames with a **depth pre-pass**: the pre-pass already culls, so a store in the main pass costs little. Check this first; it rules the card out in many forward renderers.
- Passes with little overdraw.
- Shaders where the store or discard is the point: the change is then a restructuring (a separate pass or an alternative encoding), not a deletion.

## How to tell which shape you have

1. Dump the pass list: is there a depth-only pass before the shaded pass? If yes, this card probably does not apply.
2. In the shaders of the shaded pass, grep the MSL for device-memory stores, atomics, `discard_fragment`, depth writes.
3. Run an **overdraw bench** drawing layered opaque quads far-to-near and near-to-far with a toy shader of each kind (below). A large far-to-near penalty for the shader with a store, and none without, is the card's signature on your hardware.

## The change

Move the side effect out of the opaque shaded pass (to a later pass, a compute pass or a separate draw), or make the draw state explicit so the hardware still sees it as pure. Keep the early depth test enabled.

Toy shaders for the bench (written for this page):

```metal
// toy_hsr_pure.metal
#include <metal_stdlib>
using namespace metal;
struct VOut { float4 pos [[position]]; float2 uv; };

fragment float4 frag_pure(VOut in [[stage_in]]) {
    return float4(in.uv, 0.0, 1.0);
}

// toy_hsr_store.metal: same colour, plus one device-memory side effect
fragment float4 frag_store(VOut in [[stage_in]],
                           device atomic_uint *counter [[buffer(0)]]) {
    atomic_fetch_add_explicit(counter, 1u, memory_order_relaxed);
    return float4(in.uv, 0.0, 1.0);
}
```

## Exactness

Exact if the side effect's results are reproduced elsewhere; prove by comparing the stored data and the image over recorded scenes.

## Data points

```yaml
- renderer: synthetic-bench
  shaders: native
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [fragment-overdraw]
  change: toy fragment shader with a single device-memory store against the same without
  result: "far-to-near drawing cost about 6x at 8 layers with the store; early-Z-only shaders unaffected; A/A: not recorded; runs: not recorded"
  exactness: exact
  confidence: bench-only
  shape_note: "synthetic overlapping quads; the penalty scales with overdraw"
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound (frame time not stated)
  bottleneck: [shader-bound]
  change: considered, not applied
  result: "no gain available; A/A: not recorded; runs: not recorded"
  exactness: not-applicable
  confidence: measured
  shape_note: "the frame has a depth pre-pass that already culls hidden fragments, so the main-pass shaders' stores cost little: the detection test ruled the card out before any build"
```
