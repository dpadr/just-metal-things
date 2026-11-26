# Missing or different: and the usual replacement

| Source feature | In Metal | Replacement |
|---|---|---|
| Geometry shader | none | compute pre-pass writing a vertex or indirect buffer; mesh shaders for new designs |
| Stream-out / transform feedback | none | compute or vertex-as-compute writing a buffer |
| Tessellation (hull/domain, TCS/TES) | different model: compute-written tessellation factors, a post-tessellation vertex function | port as a compute pass for factors plus a post-tessellation vertex function |
| Triangle fan, line loop, quad list | none | index-buffer conversion |
| Arbitrary border colour | three fixed colours | see [conventions.md](conventions.md#samplers) |
| 24-bit RGB textures, D24S8 | none on Apple silicon | RGBA expansion, `depth32Float_stencil8` |
| Per-resource state transitions | no states | barriers, fences, events, hazard tracking |
| Geometry/instanced draw with base vertex/instance | supported | direct |
| Multi-draw indirect | indirect command buffers | encode draws on the GPU into an indirect command buffer, or a CPU loop of indirect draws (what a simple port does first) |
| Bindless descriptors | argument buffers with resource handles | direct; the table, heap and residency rules differ |
| Subgroup operations | `simd_*` and `quad_*` functions | check availability per family |
| Float atomics, 64-bit atomics | some support exists on current systems (a 64-bit image atomic form is used by one renderer); which families is not verified here | check the feature tables **(unverified)** |
| Rasterizer-ordered views (ROV) | **raster order groups** (an attribute on a fragment function's resources that orders overlapping fragments' access); check the feature table **(general knowledge, not exercised)** | raster order groups, or tile reads at the same pixel ([same-pass-tile-reads](../cards/same-pass-tile-reads.md)) |
| Conservative rasterization | not generally available **(unverified)** | geometry expansion in the vertex stage |
| Depth bounds test | none **(unverified)** | scissor or shader test |
| Shader-written stencil reference | check availability **(unverified)** | `stencil` output where supported |
| Queries (occlusion, timestamps, pipeline statistics) | visibility result buffer; GPU timestamps (in Metal 4 from a counter heap and commit feedback); statistic counter sets are not available on every GPU family (commonly only timestamps on Apple GPUs) **(unverified)** | visibility mode counting; counter heaps for timestamps |

Reading the table: replacements are starting points. Each costs differently on a tile-based GPU, so measure ([START-HERE](../START-HERE.md)).
