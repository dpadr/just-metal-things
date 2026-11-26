# Visibility buffer

**State: placeholder.** No measurements from the authors on this renderer type yet. What follows is what to try first and why, as expectations to test, not findings.

## What to expect

- Two-stage renderers (a visibility pass, then a shading pass that fetches attributes): the shading pass may be register- and bandwidth-heavy at the same time.
- No expectations beyond that yet.

## Cards to read first

- [whole-pipelines-for-hot-shaders](../cards/whole-pipelines-for-hot-shaders.md), [hsr-safe-shaders](../cards/hsr-safe-shaders.md), [traffic-trims](../cards/traffic-trims.md)

## How to contribute data

Build the [frame map](../templates/frame-map.md), run the [triage](../START-HERE.md), and add your results as data points on the cards (format: [templates/data-point.yaml](../templates/data-point.yaml)).
