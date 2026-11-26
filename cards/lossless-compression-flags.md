---
id: lossless-compression-flags
title: Avoid texture usage flags that cost lossless compression
renderer: [forward, deferred, tiled]
hardware: []
bottleneck: [bandwidth]
effort: renderer-code
exactness: exact
detect:
  tool: mst-counters, pass-dump
  threshold: "usage flags of the biggest targets, and bandwidth share in counters"
suited_for: ["bandwidth-bound frames on hardware where usage flags cost compression"]
not_suited_for: ["frames that are not bandwidth-bound", "later GPU families where compression is applied differently"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Avoid texture usage flags that cost lossless compression

## Symptom it fixes

A large render target is read and written uncompressed because its usage flags prevent lossless compression.

## What it is suited for

Bandwidth-bound frames with large render targets created with shader-write or pixel-format-view usage that nothing needs.

## What it is not suited for, and why

- Which flags matter, and where, depends on the GPU family: check on your hardware (and see Apple's resource guidance, [tools](../tools/README.md#apples-game-porting-toolkit-skills)).
- A flag that is needed is needed: the card is about flags nothing uses.
- **[placeholder]** Universal texture compression on newer families may change this: re-measure.

## How to tell which shape you have

List the usage flags of the largest targets and check which are used. Counters: bandwidth as a share of the limiters. A low share rules the card out.

## The change

Create the targets without the unused usage flags, or alias a view only where needed.

## Exactness

Exact: the data is the same; only the storage form changes.

## Data points

No data points yet. Add one in the [data-point format](../templates/data-point.yaml) when you test this on your own frame.
