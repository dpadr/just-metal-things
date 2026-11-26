---
id: same-pass-tile-reads
title: Read an attachment at its own pixel in the same pass
renderer: [deferred, tiled, forward]
hardware: [m2]
bottleneck: [boundary-bound]
effort: renderer-code
exactness: exact-with-proof
detect:
  tool: pass-dump
  threshold: "why each pass ended; the same-pixel proof"
suited_for: ["a pass split because a draw reads its own attachment at its own pixel"]
not_suited_for: ["cross-pixel reads (filters)"]
status: open
links: [tools/README.md#apple, cards/README.md]
---

# Read an attachment at its own pixel in the same pass

## Symptom it fixes

A pass ends only so that a later draw can read what an earlier draw in the same pass wrote.

## What it is suited for

Passes split by a same-pixel read of an attachment, including the split a colour-masked reader causes.

## What it is not suited for, and why

- Cross-pixel reads (blurs, filters) need the whole attachment: no tile read.
- On a synthetic bench a real split of a large pass was nearly free, and even faster than the whole pass when most tiles were untouched, so the desk bound below may be generous.
- A tile read needs both sides in one pass and hardware support for the read form; check availability on your target hardware.

## How to tell which shape you have

In the pass dump, list why each pass ended. A split caused by a same-pixel read is the candidate; prove the read is at the same pixel.

## The change

Keep the draws in one pass and read the attachment through tile memory instead of ending the pass. A snapshot is the fallback (a copy, and the pass ends), the opposite of the technique. The colour-masked case: draws that write no colour but sample the bound attachment at their own pixel read the texture directly, so the first later colour write has to end the pass; letting those draws read the tile as well removes the split.

## Exactness

Exact if every read is at the same pixel; prove from the shader sources and a pixel diff.

## Data points

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [boundary-bound]
  change: spec only
  result: "at most 0.4 ms for one very large split; A/A: not recorded; runs: not recorded"
  exactness: not-applicable
  confidence: desk-estimate
  shape_note: "not built; the bound comes from the split's size and may be generous"
```
