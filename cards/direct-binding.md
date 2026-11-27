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

**Offline bench, fixed and validated.** The bench was fixed (a blend buffer bound, texture-pool sizes, an off-by-one in the pool allocation) and each reference run under validation first; shaders with a constant reference or a validation failure are excluded and not timed. Figures are changes in time (median over shaders / draw-weighted) under fast math, with the bench's own A/A beside them. **Open:** one shader is not exact (about -8 % / +8 % of pixels in two orders; it is also not exact under another rewrite, so it follows the shader and scene), and border-sampler safety is not yet established; exactness is not proven. Open outliers: two shaders +9 %.

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: offline shader bench
  bottleneck: [shader-bound]
  change: sampled textures on direct slots in hot shaders
  result: "-3.28 % median over 57 timed shaders (31 faster, 5 slower beyond the A/A band); draw-weighted -0.10 %, which is noise: two high-draw shaders swing by about 17 % in the A/A; 56 of 57 exact; A/A median +0.00 %, draw-weighted -2.61 %"
  exactness: approximate
  confidence: bench-validated
  shape_note: "fixed-slot textures sampled repeatedly; the median is the figure to read, the draw-weighted one is dominated by two noisy shaders"
```
