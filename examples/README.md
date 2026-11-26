# Examples

Worked examples written for this repository: small scratch Metal samples and annotated walk-throughs. Nothing here comes from any project's code; all code is toy code under MIT ([LICENSE-CODE](../LICENSE-CODE)), prose under CC BY 4.0.

| Example | What |
|---|---|
| [source-apis/formats.md](source-apis/formats.md) | A texture-format mapping table from DirectX, Vulkan and console-style formats to Metal, with the cases that have no direct equivalent |
| [source-apis/layouts.md](source-apis/layouts.md) | Swizzled (block-linear, Morton-ordered) texture layouts: how to detile into a Metal texture, with a toy CPU reference and a toy compute kernel |
| [source-apis/patterns.md](source-apis/patterns.md) | Patterns as a translator emits them from a source instruction set, and their MSL rewrites |
| [upscaling.md](upscaling.md) | Spatial and temporal upscaler setup, with what was built and what is header-only |
| [frame-generation.md](frame-generation.md) | Interpolator inputs and conventions, a camera-motion compute kernel from depth, pacing and present, and what went wrong |

Rules for adding an example: write it from scratch, say what it was tested on (or that it is untested), keep every number a toy number or cite where it came from.
