---
id: whole-pipelines-for-hot-shaders
title: Compile hot pipelines whole, not specialized from a flexible base
renderer: [forward, deferred, tiled, visibility-buffer, mesh-heavy]
hardware: [m2]
bottleneck: [shader-register-pressure, pipeline-compile-stutter]
effort: renderer-code
exactness: exact-with-proof
detect:
  tool: shader-statistics, in-run-ab
  threshold: "hot fragment shaders at or near the register ceiling (128 on M2 as reported by compiled-shader statistics), or spilling, drawn through pipelines specialized from an unspecialized base"
suited_for: ["register-heavy fragment shaders drawn through flexible (unspecialized-base) Metal 4 pipelines"]
not_suited_for: ["light shaders well under the register ceiling (figure pending re-check)"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Compile hot pipelines whole, not specialized from a flexible base

## Symptom it fixes

GPU time per frame is higher than it should be for the shaders involved, mostly on the few fragment shaders that already sit near the register ceiling, while the shader code itself is unchanged. Compile stutter is the constraint the recipe respects, not what it fixes: the flexible form is what avoids first-use hitches, and this card keeps that.

## What it is suited for

- Frames dominated by a few **register-heavy fragment shaders** (long light loops, layered material evaluation).
- Pipelines created with Metal 4 flexible (unspecialized-base) descriptors, where colour format, write mask or blend state is left open and filled in at specialization time.
- Apps that can compile in the background: the technique keeps the hitch-free first use of the flexible form and swaps in the whole pipeline when it is ready.

## What it is not suited for, and why

- **Light shaders** well under the register ceiling: the measured cost was small (figure pending re-check), which is rarely worth a second compile. Apple's own pipeline guidance describes a fixed configuration compiled whole as simpler and relatively as fast at draw time, and the SDK headers say nothing about a run-time cost either way, so the platform text does not promise a gap: measure it.
- Apps that never use flexible pipelines (nothing to recover).
- Frames that are not GPU-bound in those shaders: check the fragment share first.
- Hardware with dynamic register allocation (documented as starting with the family after M2): the step at the ceiling may be different or absent **[placeholder: not measured]**.

## How to tell which shape you have

1. Pull per-shader **registers and spill** from the compiled pipelines (shader statistics; see [tools](../tools/README.md)). List the shaders that own the most fragment time.
2. A shader at or over the register ceiling, or spilling, is a candidate.
3. Bench the **same shader compiled whole against specialized from the flexible base**, with an A/A beside it, at several register counts. The expected shape is a small cost below the ceiling, a jump at it, and a larger cost with spill. If your bench shows no gap on your shaders, rule the card out.

## The change

1. Keep creating the flexible pipeline first, so first use does not hitch.
2. In the background, compile the hot pipelines **whole** (all state specified), off the render thread.
3. When ready, swap the draw to the whole pipeline.
4. Put the whole pipelines in a pipeline archive so the next launch loads them directly.

Cautions:

- Testing from a **cold shader cache** matters: a warm cache hides the compile cost and the first-use hitch.
- `[[primitive_id]]` read `0` for every primitive in a pipeline specialized from a base with unspecialized colour state, where the whole form counted correctly, in small test programs on one Apple GPU. Hardware and filing status are not confirmed here; if you use primitive ids, check them in both forms.
- Archive keys depend on descriptor details such as order (Apple's guidance on the system cache: reordering input arrays changes the key); verify an archive actually serves the next launch.
- In one renderer, a pipeline produced by specialization was not captured by the archive serializer (only the base was). So step 4's archive holds whole pipelines and bases, not specializations.

## Exactness

Expected exact, but the two forms are different generated code, and the `primitive_id` difference is a behavioural difference between them. Confirm with a pixel diff of the two forms.

## Data points

**All figures below are pending re-check:** the offline bench they come from may have compared against a constant (black) reference, which would make its numbers invalid. The in-frame figures have not been reproduced either.

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: offline shader bench
  bottleneck: [shader-register-pressure]
  change: hot pipelines compiled whole in the background, then archived, replacing flexible-base specializations
  result: "specialization cost +1 to 3 % below 128 registers, +10 % at 128, +8 to 23 % with spill (offline bench; A/A: not recorded; runs: not recorded)"
  exactness: exact-with-proof
  confidence: pending-recheck   # bench figures: an offline bench may have rendered a constant reference; re-check before relying on them
  shape_note: "the cost concentrates where the shader is at the register ceiling; light shaders showed almost nothing; register counts as reported by the compiled-shader statistics on M2 (a third-party disassembler)"
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound
  bottleneck: [shader-register-pressure]
  change: hot pipelines compiled whole in the background, then archived (in-run A/B, ABBA)
  result: "GPU time -0.6 to -1.5 ms a frame depending on the scene; energy per frame -3 to -6 %; with the archive, the second launch's pipeline build time fell by about 93 %; A/A: not recorded; runs: not recorded"
  exactness: exact-with-proof
  confidence: single-run   # one device; in-game, not the offline bench
  shape_note: "an in-run A/B on one device, so not yet reproduced elsewhere; the gain depends on how much of the scene sits at the register ceiling"
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound
  bottleneck: [pipeline-compile-stutter]
  change: every pipeline compiled whole (not only the hot ones) and archived
  result: "archive size +2.8 %; no change in steady state; a smoother first minute; A/A: not recorded; runs: not recorded"
  exactness: exact-with-proof
  confidence: single-run   # one device, in-run A/B
  shape_note: "compiling everything whole cost a little archive space and bought smoother first use, not steady-state time"
```
