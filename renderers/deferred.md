# Deferred, G-buffer heavy

**State: placeholder.** No measurements from the authors on this renderer type yet. What follows is what to try first and why, as expectations to test, not findings.

## What to expect

- Bandwidth share is likely higher than in forward renderers, so the traffic cards may pay where they did not elsewhere.
- Without a depth pre-pass, hidden-surface removal breakers matter: shaders in the G-buffer pass that contain device stores, discards or depth writes.
- Single-pass deferred with tile reads is a candidate shape where the platform supports it.

## Cards to read first

- [pass-fusion](../cards/pass-fusion.md), [traffic-trims](../cards/traffic-trims.md), [render-area-and-dontcare-actions](../cards/render-area-and-dontcare-actions.md), [lossless-compression-flags](../cards/lossless-compression-flags.md)
- [hsr-safe-shaders](../cards/hsr-safe-shaders.md), [colour-attachment-maps](../cards/colour-attachment-maps.md), [same-pass-tile-reads](../cards/same-pass-tile-reads.md)

## How to contribute data

Build the [frame map](../templates/frame-map.md), run the [triage](../START-HERE.md), and add your results as data points on the cards (format: [templates/data-point.yaml](../templates/data-point.yaml)).
