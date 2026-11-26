# Tiled and clustered

**State: placeholder.** No measurements from the authors on this renderer type yet. What follows is what to try first and why, as expectations to test, not findings.

## What to expect

- Light-loop register pressure is the likely link to the spill-driven findings: lighting loops with many live values are where registers and spill concentrate.
- Expect the shader cards to matter first, then pass structure.

## Cards to read first

- [whole-pipelines-for-hot-shaders](../cards/whole-pipelines-for-hot-shaders.md), [flag-driven-dispatch-specialization](../cards/flag-driven-dispatch-specialization.md), [size-optimized-compile](../cards/size-optimized-compile.md), [shader-split](../cards/shader-split.md), [direct-binding](../cards/direct-binding.md)

## How to contribute data

Build the [frame map](../templates/frame-map.md), run the [triage](../START-HERE.md), and add your results as data points on the cards (format: [templates/data-point.yaml](../templates/data-point.yaml)).
