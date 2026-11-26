---
id: function-constants-for-pipeline-state
title: Choose pipeline state with function constants, not shader epilogue code
renderer: [forward, deferred, tiled, compute-heavy]
hardware: [m2]
bottleneck: [shader-bound]
effort: shader-code
exactness: exact-with-proof
detect:
  tool: shader-statistics, in-run-ab
  threshold: "blend fix-ups, alpha test or logic operations emulated as shader code that tests state per fragment"
suited_for: ["emitted MSL that tests pipeline state in every fragment (blend, alpha test, logic operations)"]
not_suited_for: ["state that really varies per draw within one pipeline"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Choose pipeline state with function constants, not shader epilogue code

## Symptom it fixes

Work per fragment on every path for state the pipeline already knows.

## What it is suited for

Shaders that emulate fixed-function state (blend fix-ups, alpha test, logic operations) as epilogue code that branches on a state word.

## What it is not suited for, and why

- State that truly varies between draws without changing the pipeline needs to stay dynamic.
- Each function-constant value is another pipeline to compile; build variants with the pipeline, not on the render thread.

## How to tell which shape you have

1. Find the pattern in your emitted MSL (epilogue code that tests state words, blend or alpha-test fix-ups); a translator's own output or a command-line SPIR-V-to-MSL run both work ([tools](../tools/README.md)).
2. Rank shaders by spill and register peak first; instruction count only between equals. Look at the pattern in the hottest few.
3. Compare registers, spill and time before and after on recorded scenes (pairbench), with an A/A beside it. If nothing moves on your shaders, rule the card out.

## The change

Choose the behaviour with function constants (or entry-point variants) when the pipeline is created. The "before" form also costs a buffer binding and a load per fragment. With the runtime test the shader always contains a `discard_fragment`, even on draws that never take it; with the constant false the discard is gone from the compiled shader. Platform guidance says a fragment function that contains a discard gives up hidden-surface removal on a tile-based GPU, so the constant may restore it for draws that do not need the test (platform guidance; our own measurement of that effect was for a different trigger, a device store, see [hsr-safe-shaders](hsr-safe-shaders.md)).

```metal
// toy_state_before.metal
fragment float4 frag_before(constant uint &state [[buffer(0)]], float4 c [[stage_in]]) {
    if ((state & 1u) != 0u && c.a < 0.5f) discard_fragment();
    return c;
}
// toy_state_after.metal
constant bool kAlphaTest [[function_constant(0)]];
fragment float4 frag_after(float4 c [[stage_in]]) {
    if (kAlphaTest && c.a < 0.5f) discard_fragment();
    return c;
}
```

## Exactness

Exact when each pipeline is built with the state its draws use; verify by pixel diff over recorded scenes.

## Data points

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound (frame time not stated)
  bottleneck: [shader-bound]
  change: blend fix-up chosen with a function constant
  result: "about 0.87 ms saved on the main pass; A/A: not recorded; runs: not recorded"
  exactness: exact
  confidence: single-run
  shape_note: "one pass, one application; measurement method not re-checked, no A/A known; the fix-up ran on every fragment of that pass"
```
