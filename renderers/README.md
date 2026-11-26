# Renderer types

For each renderer type: which cards tend to pay, which tend not, and why. The cards' own "suited for" fields carry the evidence. Unfilled rows are **[placeholder]**: no data yet.

| Renderer | Page | State |
|---|---|---|
| Forward / forward+ | [forward.md](forward.md) | two worked examples |
| Deferred, G-buffer heavy | [deferred.md](deferred.md) | **[placeholder]**. Expect bandwidth to matter more (traffic trims, memoryless intermediates, pass fusion); without a depth pre-pass hidden-surface-removal breakers matter; single-pass deferred with tile reads |
| Tiled / clustered | [tiled.md](tiled.md) | **[placeholder]**. Light-loop register pressure is the likely link to the spill-driven cards |
| Visibility buffer | [visibility-buffer.md](visibility-buffer.md) | **[placeholder]** |
| Mesh-shader heavy | [mesh.md](mesh.md) | partial: mesh work is unlabelled in traces; vertex-output narrowing has a mesh-stage exception; a compiler service crash was seen on a mesh pipeline with a mismatched fragment input; overlap for mesh stages not yet shown |
| Compute-heavy / GPU-driven | [compute.md](compute.md) | partial: in one trace compute ran beside other stages for about 1 ms a frame (not attributed to the queue); occupancy hints unmeasured **[placeholder]** |
| 2D / UI | [2d.md](2d.md) | **[placeholder]** |
