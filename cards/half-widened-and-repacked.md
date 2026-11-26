---
id: half-widened-and-repacked
title: Use native half arithmetic where widening and repacking is emulated
renderer: [forward, deferred, tiled, compute-heavy]
hardware: []
bottleneck: [shader-bound]
effort: shader-code
exactness: approximate
detect:
  tool: shader-statistics, pairbench
  threshold: "half values unpacked to float, operated on and rounded back to half in hot code"
suited_for: ["emitted MSL that widens `half` data to `float`, computes, rounds and repacks, in hot paths"]
not_suited_for: ["code where `half` is only storage", "code where rounding must differ from native half"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Use native half arithmetic where widening and repacking is emulated

## Symptom it fixes

Conversions and wider registers around arithmetic that only matters at half precision.

## What it is suited for

Hot shaders that emulate half-precision fused multiply-adds by computing in `float` and repacking.

## What it is not suited for, and why

- If half is used only as storage, the conversions are the whole cost and cannot be removed.
- For add, subtract and multiply, computing in `float` and rounding to `half` already gives the correctly rounded half result, so the widened form is exact for those and native half is a pure speed question. For **fused multiply-add** it is the other way round: float-then-round can round twice, so the widened form is the approximate one against a single-rounding source, and native half is the faithful one only if it rounds once. Whether Metal's native half `fma` rounds once is **open** (tested on one GPU; result not read here).
- Evidence of shape: in the applications looked at, hot shaders used half only as storage and the half arithmetic sat in an upscaler that was replaced, so there was no case.

## How to tell which shape you have

1. Find the pattern in your emitted MSL (`half` to `float` conversions around `fma` or multiply-add); a translator's own output or a command-line SPIR-V-to-MSL run both work ([tools](../tools/README.md)).
2. Rank shaders by spill and register peak first; instruction count only between equals. Look at the pattern in the hottest few.
3. Compare registers, spill and time before and after on recorded scenes (pairbench), with an A/A beside it. If nothing moves on your shaders, rule the card out.

## The change

```metal
// toy_half_before.metal
half2 fma_before(half2 a, half2 b, half2 c) {
    float2 r = fma(float2(a), float2(b), float2(c));
    return half2(r);
}
// toy_half_after.metal
half2 fma_after(half2 a, half2 b, half2 c) {
    return fma(a, b, c);
}
```

## Exactness

**Open.** Add, subtract and multiply: the widened form is already exact. Fused multiply-add: depends on whether native half rounds once; treat as approximate until proved.

## Data points

No data points yet. Add one in the [data-point format](../templates/data-point.yaml) when you test this on your own frame.
