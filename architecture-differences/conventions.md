# Conventions: coordinates, depth, textures, samplers

A common source of "upside-down", "inside-out" and "everything is black" bugs. Verify against each API's current documentation.

## Coordinates and depth

| | Metal | D3D12 / DXGI | Vulkan | OpenGL |
|---|---|---|---|---|
| Clip-space depth range | 0 to 1 | 0 to 1 | 0 to 1 | -1 to 1 (0 to 1 with a clip-control extension) |
| NDC y | up | up | **down** | up |
| Framebuffer / viewport origin | top-left | top-left | top-left | bottom-left |
| Texture coordinate origin | top-left | top-left | top-left | bottom-left |
| Winding (front face) | set per encoder (default clockwise **(unverified: the header gives the enum order, not a default)**) | per rasterizer state | per pipeline | per state (default counter-clockwise) |

- Depth ported from OpenGL must be remapped (`z' = 0.5 z + 0.5 w`) or the projection rebuilt for 0..1.
- Vulkan's downward NDC y means a flip on the way in (negative viewport height, or flipping in the vertex stage).
- Reversed-depth (1 near, 0 far) is a projection and compare-function choice in every API; frame interpolation and upscaler APIs take a flag ([examples/frame-generation.md](../examples/frame-generation.md)).
- A texture sampled with a bottom-left origin is upside down in Metal unless the coordinate is flipped.

## Primitive types

Metal draws points, lines, line strips, triangles and triangle strips. **No triangle fans, line loops, quads or adjacency primitives**: convert on the CPU or in compute (a fan of N triangles becomes an index buffer). Primitive restart is always on for indexed strips (the all-ones index) and cannot be turned off, so a source that relies on it being off needs care **(general knowledge, not exercised)**.

## Samplers

- **Border colours:** Metal's `clamp_to_border` offers only transparent black, opaque black and opaque white, not an arbitrary RGBA border. Sources with a custom border colour need a workaround: a second "border" sampler plus a mix in the shader (what one translator does), chosen **per pipeline with a function constant** so shaders that do not need it pay nothing, or a padded texture. Check which GPU families support border-clamp addressing at all.
- **Anisotropy, LOD bias, comparison samplers** exist; check limits (maximum anisotropy 16 **(unverified: the header states only the default)**).
- **Unnormalized coordinates** are supported only with restrictions (no mipmaps, clamp addressing); check the sampler descriptor limits. **(unverified)**
- **Texel fetch** (`read` on a texture) bypasses the sampler; out-of-range reads are defined by the API, not as border colours. **(unverified)**
- **Binding limits in an argument table** (from the headers): 16 samplers, 128 texture slots and 31 buffers per stage; plan shared samplers.

## Texture formats and swizzles

See [examples/source-apis/formats.md](../examples/source-apis/formats.md): no 24-bit RGB, no D24S8 on Apple silicon, block-compression support varies, and a component swizzle is a texture-view property.

## Shading language differences that bite

- MSL is C++14-based up to MSL 3.x and C++17-based from the current default language version: no recursion, no function pointers in shaders (visible function tables aside), **no `discard` as a statement** (`discard_fragment()`), integer division by zero is undefined, `fract`, `mix`, `step` follow the MSL definitions: check edge cases (negative inputs to `fmod`/`fract`).
- Matrices are column-major with `M * v`; a row-major source needs a transpose or reversed multiplication order.
- The default math mode depends on the language standard version in the SDK. With the offline compiler's default, fast math lets float compares and arithmetic assume no NaN or infinity (the run-time compile path's default was not checked). `isnan` itself survives in every mode ([nan-aware-compare-chains](../cards/nan-aware-compare-chains.md)).
