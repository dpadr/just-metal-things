---
id: nan-guards-on-sample-coordinates
title: Drop NaN guards on sample coordinates where the sampler already defines the result
renderer: [forward, deferred, tiled, compute-heavy]
hardware: []
bottleneck: [shader-bound]
effort: shader-code
exactness: exact-with-proof
detect:
  tool: shader-statistics, pairbench
  threshold: "`select(uv, 0, isnan(uv))` before samples in hot code"
suited_for: ["emitted MSL that replaces NaN coordinates with zero before every sample"]
not_suited_for: ["samplers whose NaN behaviour differs from the wanted one"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Drop NaN guards on sample coordinates where the sampler already defines the result

## Symptom it fixes

A compare and a select per sampled coordinate component, on every sample.

## What it is suited for

Shaders that sanitize coordinates to match a source whose texture units define NaN coordinates as zero.

## What it is not suited for, and why

- Where the sampler's own result for a NaN coordinate is not what the source defines, the guard is doing real work. Prove per sampler state; the sampler's result for a NaN coordinate can depend on address mode, filter and hardware, so "per sampler state" also means per hardware.
- NaN coordinates may not occur at all in your content: then the guard is dead code, and a census of how often it triggers decides.

## How to tell which shape you have

1. Find the pattern in your emitted MSL (`select` or ternary on `isnan` of a coordinate, just before `sample`); a translator's own output or a command-line SPIR-V-to-MSL run both work ([tools](../tools/README.md)).
2. Rank shaders by spill and register peak first; instruction count only between equals. Look at the pattern in the hottest few.
3. Compare registers, spill and time before and after on recorded scenes (pairbench), with an A/A beside it. If nothing moves on your shaders, rule the card out.

## The change

Drop the guard where the sampler's NaN behaviour is the wanted one.

```metal
// toy_guard_before.metal
float4 fetch_before(texture2d<float> t, sampler s, float2 uv) {
    float2 safe = select(uv, float2(0.0), isnan(uv));
    return t.sample(s, safe);
}
// toy_guard_after.metal
float4 fetch_after(texture2d<float> t, sampler s, float2 uv) {
    return t.sample(s, uv);
}
```

## Exactness

Exact only where the sampler's result for NaN coordinates matches the guarded one; prove per sampler state; reading documentation alone is not enough.

## Data points

**Math mode:** the guard (a bit test plus a select) survives in fast, relaxed and safe math alike; nothing has been measured under any of them.

No data points yet. Add one in the [data-point format](../templates/data-point.yaml) when you test this on your own frame.
