---
id: direct-binding
title: Bind hot textures and samplers directly instead of through an argument-buffer struct
renderer: [forward, deferred, tiled, compute-heavy]
hardware: [m2]
bottleneck: [shader-register-pressure, shader-bound]
effort: renderer-code
exactness: approximate   # an 8-pixel difference in one scene is unresolved
detect:
  tool: shader-statistics, pairbench
  threshold: "descriptor loads per sample in the listing of hot shaders that sample many fixed-slot textures"
suited_for: ["hot shaders sampling many fixed-slot textures, especially inside loops"]
not_suited_for: ["bindless-only shaders", "shaders that sample once"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Bind hot textures and samplers directly instead of through an argument-buffer struct

## Symptom it fixes

Each texture and sampler is loaded from a struct field before every sample.

## What it is suited for

Hot fragment shaders that reach fixed-slot textures and samplers through one argument-buffer struct.

## What it is not suited for, and why

- Shaders that index textures dynamically (bindless) need the argument buffer.
- A shader that samples once pays the descriptor load once: nothing to win.
- **Open:** one scene with a real 8-pixel difference and border-sampler safety are still being checked.

## How to tell which shape you have

1. In the compiled listing of the hottest shaders, count descriptor loads per sample.
2. Look for the same fixed slot loaded in a loop.
3. Compare registers, instruction count and time with the textures on direct slots, using pairbench with an A/A.

## The change

Pass the hot, fixed-slot textures and samplers as direct stage parameters; keep the argument buffer for the rest. Renderer side: the argument table must be created with texture and sampler slots (16 samplers is the binding limit, per the SDK headers; textures are not the constraint in Metal 4), and table slots are shared by every draw of a stage, so they must be re-set per draw even when the argument buffer is reused.

```metal
// toy_bind_before.metal
struct Args { texture2d<float> a; texture2d<float> b; sampler s; };
float4 mix_before(constant Args &args, float2 uv) {
    return args.a.sample(args.s, uv) + args.b.sample(args.s, uv);
}
// toy_bind_after.metal
float4 mix_after(texture2d<float> a, texture2d<float> b, sampler s, float2 uv) {
    return a.sample(s, uv) + b.sample(s, uv);
}
```

## Exactness

Expected exact (the same textures and samplers are sampled), but a pixel difference was seen in one scene and border-address samplers are unchecked: prove it before relying on it.

## Data points

**Offline bench, constant-reference scenes excluded.** An earlier version of these figures was marked pending because the bench could render a constant reference frame (meaningless timing, trivial exactness). The bench verdicts were recomputed without those scenes; no direction changed. Figures are changes in time, median over scenes / draw-weighted. Measured under fast math. **Open:** one scene showed a real 8-pixel difference, and the safety of the change with border-address samplers is not yet established, so exactness is not proven. **Pending re-check:** bench re-run after fixes to the bench's bindings (an unbound buffer and an off-by-one in the texture-pool allocation made pool textures read zero in some scenes); the figures below have not changed.

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: offline shader bench
  bottleneck: [shader-bound]
  change: sampled textures on direct slots in hot shaders
  result: "-3.28 % median, -1.81 % draw-weighted; A/A: not recorded; runs: not recorded"
  exactness: approximate
  confidence: pending-recheck   # bench re-run after fixes to the bench's bindings
  shape_note: "fixed-slot textures sampled repeatedly; one scene with a real 8-pixel difference is still open, and border-sampler safety is pending"
```
