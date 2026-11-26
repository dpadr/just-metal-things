# Swizzled texture layouts: detiling into a Metal texture

Many GPUs store textures in a **swizzled** layout (block-linear tiles, Morton / Z-order) so that texels near each other in 2D are near in memory. Metal textures are opaque: you cannot hand it a tiled buffer and say "this is a texture". Data that arrives swizzled has to be **detiled** into a linear buffer (or directly into a texture region) first.

This page shows the idea with a toy layout, not any real hardware's layout.

## The toy layout

Z-order (Morton) within 8x8 texel tiles, tiles in row-major order. Bits of x and y are interleaved: `m = interleave(x & 7, y & 7)`.

```python
# scratch CPU reference: Morton detile of an 8x8-tile texture, 4 bytes per texel
def part1by1(v):                      # spread the low 3 bits of v: b2b1b0 -> 0b2 0b1 0b0
    v &= 7; v = (v | (v << 2)) & 0x13; v = (v | (v << 1)) & 0x15; return v

def morton(x, y): return part1by1(x) | (part1by1(y) << 1)

def detile(src: bytes, width: int, height: int, bpp: int = 4) -> bytes:
    tiles_x = (width + 7) // 8
    out = bytearray(width * height * bpp)
    for y in range(height):
        for x in range(width):
            tile = (y // 8) * tiles_x + (x // 8)
            off = (tile * 64 + morton(x % 8, y % 8)) * bpp
            dst = (y * width + x) * bpp
            out[dst:dst + bpp] = src[off:off + bpp]
    return bytes(out)
```

## The same on the GPU (toy compute kernel)

```metal
// scratch example: one thread per texel; reads the tiled buffer, writes a texture
#include <metal_stdlib>
using namespace metal;

struct DetileParams { uint width; uint height; uint tilesX; };

static inline uint part1by1(uint v) { v &= 7u; v = (v | (v << 2)) & 0x13u; v = (v | (v << 1)) & 0x15u; return v; }

kernel void detile_rgba8(device const uint *src [[buffer(0)]],
                         constant DetileParams &p [[buffer(1)]],
                         texture2d<float, access::write> dst [[texture(0)]],
                         uint2 gid [[thread_position_in_grid]])
{
    if (gid.x >= p.width || gid.y >= p.height) return;
    uint tile = (gid.y / 8u) * p.tilesX + (gid.x / 8u);
    uint m = part1by1(gid.x % 8u) | (part1by1(gid.y % 8u) << 1);
    uint texel = src[tile * 64u + m];
    dst.write(float4(uchar4(as_type<uchar4>(texel))) / 255.0, gid);
}
```

## What matters on a real layout

- **Read the layout from documentation or measurement**, do not guess: tile size, which address bits come from x and y, how tile rows pad to a multiple, how mip levels and array slices are placed.
- **Pitch and padding:** the allocation is rounded up to whole tiles; width and height in the file are not the allocation.
- **Compressed formats** tile in blocks, not texels: the unit is a block.
- **Cost:** detile once at load, not per frame, unless the data is updated every frame; then keep the detile in a compute pass beside other work (see [second-queue-render-routing](../../cards/second-queue-render-routing.md) for the hazards).
- **Test with a known pattern:** upload a gradient, detile, compare against the original linear image with [pixdiff](../../tools/bench/pixdiff.py).
