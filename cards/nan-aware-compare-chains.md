---
id: nan-aware-compare-chains
title: Fold NaN-aware compare chains into one negated compare
renderer: [forward, deferred, tiled, compute-heavy]
hardware: [m2]
bottleneck: [shader-bound]
effort: shader-code
exactness: exact-with-proof
detect:
  tool: shader-statistics, pairbench
  threshold: "chains like `a >= b || isnan(a) || isnan(b)` in hot code"
suited_for: ["compare chains that are true when either operand is NaN"]
not_suited_for: ["a fold that flattens a branch inside a loop", "fast math, where the rewrite is exact only as far as the compiled code keeps the unordered half"]
status: bench-only
links: [tools/README.md#apple, cards/README.md]
---

# Fold NaN-aware compare chains into one negated compare

## Symptom it fixes

Three compares and two ORs where one negated ordered compare has the same truth table.

## What it is suited for

Fill-heavy shaders and others with many compares in chains that are true when either operand is NaN.

## What it is not suited for, and why

- A fold that turns a branch into straight-line code inside a loop can lose time: check loops separately.
- **Math mode:** the NaN tests compile to integer bit tests in every mode, so fast math does not delete them. The "before" form stays a compare, a branch, two bit tests and an OR and is right whatever the float compare does with a NaN. The "after" form is a single compare that, in fast mode, carries the no-NaN flags, so the compiler may treat NaN as it likes there. The rewrite is exact by construction under relaxed and safe math; under fast math it is exact only as far as the compiled code keeps the unordered half, so check the listing or a pixel diff.
- No static test separated winners from losers in the set measured: judge by measurement.

## How to tell which shape you have

1. Find the pattern in your emitted MSL (`isnan` combined with a compare); a translator's own output or a command-line SPIR-V-to-MSL run both work ([tools](../tools/README.md)).
2. Rank shaders by spill and register peak first; instruction count only between equals. Look at the pattern in the hottest few.
3. Compare registers, spill and time before and after on recorded scenes (pairbench), with an A/A beside it. If nothing moves on your shaders, rule the card out.

## The change

`a >= b || isnan(a) || isnan(b)` is `!(a < b)`: the ordered compare is false when either side is NaN, so its negation is true exactly in the three cases the chain lists.

```metal
// toy_nan_before.metal
bool ge_or_unordered_before(float a, float b) {
    return a >= b || isnan(a) || isnan(b);
}
// toy_nan_after.metal
bool ge_or_unordered_after(float a, float b) {
    return !(a < b);
}
```

Sibling forms, so nobody improvises: greater-or-unordered is the negation of less-or-equal; less-or-unordered is the negation of greater-or-equal; a chain that ANDs "not NaN" tests onto an ordered compare is just the ordered compare; not-equal is already true for NaN. Vector forms need the same care per component.

## Exactness

Exact by the truth table for the compares shown, under relaxed and safe math; under fast math see the caveat above. Check each variant separately before folding it.

## Data points

**Offline bench, fixed and validated.** The bench was fixed (a blend buffer bound, texture-pool sizes, an off-by-one in the pool allocation) and each reference run under validation first; shaders with a constant reference or a validation failure are excluded and not timed. Figures are changes in time (median over shaders / draw-weighted) under fast math, with the bench's own A/A beside them. Open outlier: one shader not exact.

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: offline shader bench
  bottleneck: [shader-bound]
  change: compare chains folded to one negated compare
  result: "-1.11 % median, -3.18 % draw-weighted over 60 timed shaders (20 faster, 4 slower beyond the A/A band; the slowest two +5 %, inside the A/A noise of those shaders); 59 of 60 exact, one not exact (new on the fixed bench, open); A/A draw-weighted +1.07 %"
  exactness: exact-with-proof
  confidence: bench-validated
  shape_note: "fill-heavy shaders with many compares gain most; the fold can lose where it flattens a branch inside a loop"
```
