---
id: colour-attachment-maps
title: Use colour-attachment maps to merge passes that switch attachment subsets
renderer: [deferred, tiled]
hardware: [m2]
bottleneck: [boundary-bound]
effort: renderer-code
exactness: exact-with-proof
detect:
  tool: pass-dump
  threshold: "attachment sets of consecutive passes and who samples whom"
suited_for: ["renderers that switch multiple-render-target subsets between otherwise mergeable passes"]
not_suited_for: ["chains that sample the previous pass across pixels", "chains with no subset switching"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Use colour-attachment maps to merge passes that switch attachment subsets

## Symptom it fixes

Consecutive passes split only because they write different subsets of the same attachments.

## What it is suited for

Deferred or multi-target renderers whose passes alternate between attachment subsets while reading nothing across pixels.

## What it is not suited for, and why

- Cross-pixel readers cannot merge.
- If no pair of consecutive passes switches subsets, there is nothing to merge.

## How to tell which shape you have

Dump the attachment sets of consecutive passes and who samples whom. A pair that differs only in subset, with no cross-pixel read, is a candidate.

## The change

Create one pass with the union of attachments. The map is set on the render encoder per draw group; the pass descriptor must enable mapping support, and the pipeline declares that it inherits the mapping (see Apple's pipeline guidance in [tools](../tools/README.md#apples-game-porting-toolkit-skills)).

## Exactness

Exact if load and store actions of the merged pass reproduce those of the originals.

## Data points

```yaml
- renderer: census
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [boundary-bound]
  change: considered, not applied
  result: "no consecutive passes differed only in attachment subset, and the pass chains sampled the previous pass across pixels: no candidates; A/A: not recorded; runs: not recorded"
  exactness: not-applicable
  confidence: desk-estimate
  shape_note: "a desk census; nothing to merge in these frames"
```
