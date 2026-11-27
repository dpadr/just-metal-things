# The buffet: technique cards

One file per technique. Every technique is a card whether or not it paid anywhere: a result that did not pay is a data point for one shape, on the card, not a verdict on the technique. Card format: [templates/card.md](../templates/card.md). The machine-readable index is [../index.yaml](../index.yaml).

## Effort values

The `effort` field says where the change is made:

- **desk**: no build; analysis, a detection test or a rule-out.
- **bench**: a bench or microbenchmark is enough to decide.
- **renderer-code**: CPU-side Metal code: the engine's renderer, a port layer, or a translation layer.
- **shader-code**: the MSL itself, hand-written or emitted by a translator or converter.

## Exactness values

- **exact**: the same operations in the same order, so the output is identical by construction.
- **exact-with-proof**: expected to give the same output, with a stated condition and a check (a pixel diff over recorded scenes against an A/A floor, a frame-map review). The data point or the card says whether the proof is done or still outstanding.
- **approximate**: the output can differ (rounding, a few pixels); the card names the difference class.
- **not-applicable**: nothing was applied (a census, a considered-and-dropped candidate).

## Status values

`status` describes the evidence for the technique, not the outcome for one frame: **measured** (applied and measured in a frame), **bench-only** (measured in a bench or microbenchmark only), **open** (not yet measured). A rule-out on one shape (no overdraw, no depth pre-pass, not bandwidth-bound) is a data point on the card, not a status.

## Data-point fields

`renderer` in a data point is one of forward+, forward, deferred, tiled, visibility-buffer, mesh-heavy, compute-heavy, 2d, synthetic-bench or census. `confidence` is one of measured, bench-only, single-run, desk-estimate, not-re-checked, pending-recheck, bench-constant-reference-excluded, bench-validated (a bench fixed and run with validation first, constant-reference and validation failures excluded). A result without an A/A spread or run count says so ("A/A: not recorded; runs: not recorded"): no number is implied.

## Written

| Card | Effort | Exactness | Status |
|---|---|---|---|
| [alias-flush-scope](alias-flush-scope.md) | renderer-code | exact-with-proof | open |
| [binding-cache](binding-cache.md) | renderer-code | exact | bench-only |
| [colour-attachment-maps](colour-attachment-maps.md) | renderer-code | exact-with-proof | open |
| [commit-when-the-gpu-runs-dry](commit-when-the-gpu-runs-dry.md) | renderer-code | exact | open |
| [denormal-flush-before-operation](denormal-flush-before-operation.md) | shader-code | exact-with-proof | bench-only |
| [direct-binding](direct-binding.md) | renderer-code | exact-with-proof | open |
| [encode-ahead](encode-ahead.md) | renderer-code | exact-with-proof | open |
| [fences-instead-of-queue-barriers](fences-instead-of-queue-barriers.md) | renderer-code | exact-with-proof | open |
| [flag-driven-dispatch-specialization](flag-driven-dispatch-specialization.md) | shader-code | exact-with-proof | bench-only |
| [flat-index-reads](flat-index-reads.md) | shader-code | exact | bench-only |
| [function-constants-for-pipeline-state](function-constants-for-pipeline-state.md) | shader-code | exact-with-proof | open |
| [half-widened-and-repacked](half-widened-and-repacked.md) | shader-code | exact-with-proof | open |
| [hsr-safe-shaders](hsr-safe-shaders.md) | desk | exact-with-proof | measured |
| [lock-free-submit](lock-free-submit.md) | renderer-code | exact | open |
| [lossless-compression-flags](lossless-compression-flags.md) | renderer-code | exact | open |
| [nan-aware-compare-chains](nan-aware-compare-chains.md) | shader-code | exact-with-proof | bench-only |
| [nan-guards-on-sample-coordinates](nan-guards-on-sample-coordinates.md) | shader-code | exact-with-proof | open |
| [native-fp16](native-fp16.md) | shader-code | exact-with-proof | open |
| [pass-fusion](pass-fusion.md) | renderer-code | exact-with-proof | measured |
| [pass-reorder](pass-reorder.md) | renderer-code | exact-with-proof | open |
| [rebuilt-then-undone-arithmetic](rebuilt-then-undone-arithmetic.md) | desk | exact | measured |
| [relaxed-barriers-stage-overlap](relaxed-barriers-stage-overlap.md) | renderer-code | exact-with-proof | open |
| [render-area-and-dontcare-actions](render-area-and-dontcare-actions.md) | renderer-code | exact-with-proof | open |
| [reroll-unrolled-loops](reroll-unrolled-loops.md) | shader-code | exact-with-proof | open |
| [runtime-constant-helper](runtime-constant-helper.md) | shader-code | exact-with-proof | bench-only |
| [same-pass-tile-reads](same-pass-tile-reads.md) | renderer-code | exact-with-proof | open |
| [second-queue-render-routing](second-queue-render-routing.md) | renderer-code | exact-with-proof | open |
| [shader-split](shader-split.md) | renderer-code | exact-with-proof | open |
| [size-optimized-compile](size-optimized-compile.md) | bench | exact-with-proof | open |
| [suspend-resume-parallel-encoding](suspend-resume-parallel-encoding.md) | renderer-code | exact | open |
| [traffic-trims](traffic-trims.md) | renderer-code | exact-with-proof | open |
| [trunc-before-int-conversion](trunc-before-int-conversion.md) | shader-code | exact-with-proof | bench-only |
| [uniform-precompute](uniform-precompute.md) | renderer-code | exact-with-proof | open |
| [vertex-output-narrowing](vertex-output-narrowing.md) | renderer-code | exact-with-proof | open |
| [whole-pipelines-for-hot-shaders](whole-pipelines-for-hot-shaders.md) | renderer-code | exact-with-proof | open |
