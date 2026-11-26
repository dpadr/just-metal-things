# Queues, barriers, aliasing

## Queue model

| | Source APIs | Metal |
|---|---|---|
| Queues | Vulkan: queue families (graphics, compute, transfer); D3D12: direct, compute and copy queues | `MTLCommandQueue` (and in Metal 4 `MTL4CommandQueue`): multiple queues are allowed; they are not tied to an engine type |
| Async compute | a compute queue runs beside graphics | a second queue can overlap compute with rendering ([second-queue-render-routing](../cards/second-queue-render-routing.md): overlap in a bench, and a stall when a render buffer waited across queues) |
| Ordering within a queue | submission order for dependent work | command buffers execute in submission order unless dependencies and barriers allow overlap; stages of different passes may overlap ([relaxed-barriers-stage-overlap](../cards/relaxed-barriers-stage-overlap.md)) |
| Cross-queue ordering | semaphores / fences / events | **events across queues** (queue-level wait and signal); **fences between encoders** (in Metal 4 an encoder-level primitive, "update after stages" / "wait before stages"; used only inside one command buffer on one queue here, not verified across queues) |
| Copy engines | dedicated transfer queue | in the older model blit encoders; in Metal 4 copies are encoded on the compute encoder (no separate blit encoder); no separate queue is needed on unified memory |

## Barriers and hazards

- **Vulkan** pipeline barriers name source and destination stages and access masks; **D3D12** resource barriers name resource states. **Metal** has no resource states: dependencies are barriers (stage to stage, with a visibility option), fences between encoders, events across queues, or automatic hazard tracking for resources that opt in.
- Translate **dependencies**, not state names: a "shader-read to render-target-write" transition means a producer-consumer ordering between two encoders. Use the [frame map](../templates/frame-map.md) to find the true pairs, then the narrowest barrier.
- **Hazard tracking:** in the older command-buffer model resources are tracked automatically unless created untracked; automatic tracking is simple and sometimes over-serializes, untracked needs a correct dependency list. In the Metal 4 model, **as we used it**, the application issues every barrier itself; we know of no automatic tracking there (our usage, not a reading of the whole API). Heaps default to untracked (per the SDK headers).
- Overlap between passes depends on **which barrier form** you use. A consumer barrier's cost depends on its **visibility option, not its stage list** (alias visibility removed all overlap whichever stages it named; device visibility kept it) ([alias-flush-scope](../cards/alias-flush-scope.md)). The SDK says a consumer barrier applies to subsequent work in the current encoder and should be encoded close to the consuming command.

## Aliasing

- Vulkan memory aliasing and D3D12 placed resources reuse memory between resources whose lifetimes do not overlap. Metal's equivalent is **heap aliasing** (`makeAliasable`, the automatic-heap model) and **placement-heap** allocations (a texture created at an explicit offset: what one renderer uses for shared ranges).
- A barrier with alias visibility is meant for several addresses mapping the same memory at the same time; platform guidance says reused placement-heap ranges need only device visibility (open: whether this applies to your use).
- Aliased memory must be covered when you scope a flush: textures at one heap offset, textures over a buffer's bytes, overlapping buffers, and writers that are not attachments (storage images and buffers).

## Memory model

- Unified memory; **shared**, **private** and **memoryless** storage modes (memoryless only on tile-based hardware, for attachments never stored).
- Private storage for GPU-only data (the output texture of a frame interpolator or upscaler must be private); shared for data the CPU writes.
- **Residency sets** (Metal 4) say which allocations the GPU can touch; resources in a set are wired. See [known-issues/residency-set-on-queue.md](../known-issues/residency-set-on-queue.md).
