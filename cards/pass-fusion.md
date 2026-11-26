---
id: pass-fusion
title: Merge adjacent render passes (pass fusion)
renderer: [deferred, tiled, forward]
hardware: [m2]
bottleneck: [bandwidth, boundary-bound]
effort: renderer-code
exactness: exact-with-proof
detect:
  tool: pass-dump, boundarybench, mst-counters
  threshold: "boundaries that carry real store and load traffic, with the GPU not hiding them behind neighbouring work"
suited_for: ["boundaries with real store/load traffic that the GPU cannot hide, many mergeable same-pixel pairs"]
not_suited_for: ["boundaries that hide behind neighbouring work", "frames with few same-pixel pairs", "pairs where the second pass samples the first across pixels"]
status: bench-only
links: [tools/README.md#apple, cards/README.md]
---

# Merge adjacent render passes (pass fusion)

## Symptom it fixes

On a tile-based GPU every render pass ends by storing its attachments and the next begins by loading them. Many small passes mean many boundaries, with idle time and memory traffic at each.

## What it is suited for

- **Bandwidth-bound** frames, typically G-buffer-heavy or large multi-render-target renderers, where boundary stores and loads are a real share of the limiters.
- Chains of passes that touch the **same pixels in the same order** (a pass that reads only the previous pass's output at its own pixel), which can become one pass with tile-memory reads or a changed attachment order.

## What it is not suited for, and why

- **Boundaries that hide behind other work.** In our measurements a boundary's store and load mostly disappear beside neighbouring passes. Estimating the gain from span arithmetic (passes × cost per boundary) overstates it: bench the boundary *beside its real neighbours*.
- **Cross-pixel readers** (blurs, filters): the second pass needs the whole first pass, so they cannot merge.
- Frames that are not bandwidth-bound: counters will show the load/store share is small.
- Synthetic benches mislead the other way: with cleared tiles, boundaries look nearly free. A real split of one long pass has run *faster* than the whole pass on synthetic content. Use real content.
- Fusing is not cheaper just because it is simpler: structure matters more than pass counts, and a single-boundary trim that serialized stages elsewhere measured nothing.

## How to tell which shape you have

1. Dump the passes: attachments, load and store actions, draws, why each pass ended, and who samples whom.
2. Count mergeable pairs: same attachment set or subset, and the second pass reads only at its own pixel.
3. Take a counters capture ([tools](../tools/README.md)): read and write bandwidth as a share of the limiters. A small share rules the card out.
4. Microbench one boundary next to realistic neighbours. If the measured cost is a small fraction of your desk estimate, stop.

## The change

Merge the pair into one pass; move cross-pass reads of the shared attachment to tile reads at the same pixel; keep a split where a colour-masked reader forces one. A pass cut inside a pass has no early-commit form, so commit timing interacts: re-test after.

## Exactness

Exact if the merged pass reproduces the same reads at the same pixels; prove by comparing images over recorded scenes with an A/A floor.

## Data points

```yaml
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: not stated
  frame: GPU-bound (frame time not stated)
  bottleneck: [boundary-bound]
  change: merge of the few mergeable adjacent pass pairs
  result: "-0.04 and -0.01 ms against a desk estimate of 0.5 to 1.6 ms; A/A: not recorded; runs: not recorded"
  exactness: exact
  confidence: bench-only
  shape_note: "boundaries hid behind neighbouring work and the frame was not bandwidth-bound, so the traffic the merge removes was small; the desk estimate summed boundary costs as if they were serial"
- renderer: forward+
  shaders: translated
  hardware: M2-class Mac
  resolution: bench
  frame: bench
  bottleneck: [boundary-bound]
  change: one long pass split in two on synthetic content
  result: "the split version ran faster than the whole pass; A/A: not recorded; runs: not recorded"
  exactness: exact
  confidence: bench-only
  shape_note: "synthetic content with cleared tiles; shows boundaries can be cheaper than their reputation, not that splitting is a technique"
```
