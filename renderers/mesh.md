# Mesh-shader heavy

**State: partial.** Some observations from a renderer whose main pass and shadow cascades were mesh passes; no clean data points yet.

## What was seen

- Mesh and task work carried **no label of its own** in a Metal System Trace and showed as unlabelled intervals after its encoder; a stage table that does not reattribute them silently loses the passes. See [method](../method/measuring.md).
- Vertex-output narrowing has a mesh-stage exception: [vertex-output-narrowing](../cards/vertex-output-narrowing.md).
- A compiler crash was seen on mesh and task shaders with the trunc-dropped form: [trunc-before-int-conversion](../cards/trunc-before-int-conversion.md). A compiler-service death was seen building a mesh pipeline whose fragment input the mesh stage did not declare (a mismatch, instead of a link error). Neither is confirmed filed.
- Frame capture could not profile some mesh pipelines in our tests, and hung with two queues.
- Overlap for mesh stages has **not yet been shown**: **[placeholder]**.

## Cards to read first

[alias-flush-scope](../cards/alias-flush-scope.md), [relaxed-barriers-stage-overlap](../cards/relaxed-barriers-stage-overlap.md), [whole-pipelines-for-hot-shaders](../cards/whole-pipelines-for-hot-shaders.md).
