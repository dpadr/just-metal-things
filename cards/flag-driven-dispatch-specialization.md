---
id: flag-driven-dispatch-specialization
title: Specialize code after a flag-driven dispatch
renderer: [forward, deferred, tiled, compute-heavy]
hardware: [m2]
bottleneck: [shader-register-pressure]
effort: shader-code
exactness: exact-with-proof
detect:
  tool: shader-statistics, pairbench
  threshold: "hot shader spills, or its register peak is far above what any single path needs"
suited_for: ["emitted MSL that carries boolean flags set in branches and tested later, around a loop"]
not_suited_for: ["flags the compiler already resolves: straight-line code with the flag set and tested in the same block"]
status: bench-only
links: [tools/README.md#apple, cards/README.md]
---

# Specialize code after a flag-driven dispatch

## Symptom it fixes

A hot shader has a high register peak and spills, although no single path through it needs that many registers.

## What it is suited for

MSL produced by a translator or generator that rebuilt structured control flow with **loop-carried boolean flags**: a branch sets a flag, a later block tests the flag to decide what runs next. Every arm's values stay live across the back edge because the compiler cannot prove which arm the flag selects. The register peak and the spill are false liveness.

## What it is not suited for, and why

- Flags set and tested in the same basic block: the compiler folds them already.
- Shaders with no loop around the dispatch: little carried state, nothing to un-carry.
- Shaders that are not register- or spill-bound: instruction count alone does not predict time, so a smaller shader may not be faster.

## How to tell which shape you have

1. Rank shaders by **spill and register peak** from shader statistics, hottest first.
2. In the MSL of the top few, look for a boolean (or small integer) assigned in branches and tested after a join, inside a loop.
3. Compile the specialized form of one such shader and compare registers and spill before and after (pairbench). If spill does not move, rule the card out for that shader.

## The change

Give each flag value its own copy of the code that follows the dispatch, so each path becomes a plain branch and values from the unused arm die immediately.

Toy illustration (written for this page; not from any real shader). Before, a decision made late in one iteration is applied at the head of the next, so both candidate values stay live around the loop:

```metal
// toy_flags_before.metal
struct Params { uint count; float thresh; float2 step; };

float4 gather_before(texture2d<float> tex, sampler s, float2 uv,
                     constant Params &p)
{
    float4 acc = 0.0;
    float4 va = 0.0, vb = 0.0;   // both live across the back edge
    bool have = false, took_a = false;

    for (uint i = 0; i < p.count; ++i) {
        if (have) {                       // consume last iteration's choice
            acc += took_a ? va : vb;
        }
        float4 t = tex.sample(s, uv + float(i) * p.step);
        if (t.w > p.thresh) { va = t * t; took_a = true; }
        else                { vb = t.wzyx; took_a = false; }
        have = true;
    }
    if (have) acc += took_a ? va : vb;
    return acc;
}
```

After: each arm's value is applied where it is made, in the same order, so nothing from the other arm is carried:

```metal
// toy_flags_after.metal
float4 gather_after(texture2d<float> tex, sampler s, float2 uv,
                    constant Params &p)
{
    float4 acc = 0.0;
    for (uint i = 0; i < p.count; ++i) {
        float4 t = tex.sample(s, uv + float(i) * p.step);
        if (t.w > p.thresh) acc += t * t;
        else                acc += t.wzyx;
    }
    return acc;
}
```

The two return the same value because the order of additions is preserved. Real shaders are rarely this clean: the rewrite is mechanical only when the code after the dispatch can be copied per flag value without changing side effects, so prove it for each shader.

## Exactness

Exact with proof: compare outputs over recorded scenes with an A/A floor; for float code keeping the order of operations, as above, keeps it exact; otherwise the card moves to *approximate*.

## Data points

**Offline bench, fixed and validated.** The bench was fixed (a blend buffer bound, texture-pool sizes, an off-by-one in the pool allocation) and each reference run under validation first; shaders with a constant reference or a validation failure are excluded and not timed. Figures are changes in time (median over shaders / draw-weighted) under fast math, with the bench's own A/A beside them. The earlier +10 % cost case stays withdrawn (its reference was degenerate).

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: offline shader bench
  bottleneck: [shader-register-pressure]
  change: code after a flag dispatch specialized per flag value
  result: "-20.90 % median, -21.07 % draw-weighted over 120 timed shaders (110 faster by more than 2 %, 2 slower by more than 2 %, the slowest +3.6 %); 119 of 120 bit-exact (the one other differs by fusing drift of at most 2.3e-7, bit-exact with fusing off); 19 failed validation and 17 had a constant reference, not timed; A/A: not quoted in the rerun summary"
  exactness: exact-with-proof
  confidence: bench-validated
  shape_note: "the gain tracks spill removed, not instructions removed; shaders without spill gained little; open: one shader still has a constant reference on the fixed bench, so its cost is not measured"
```
