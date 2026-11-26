# Texture format mapping: source APIs to Metal

A scratch mapping table. **Verify every row against the SDK headers and the feature-set tables for your target hardware**: support for some formats differs between Mac GPUs, Apple-silicon Macs and iPhones/iPads, and this table is a starting point, not a guarantee.

## Colour formats

| Source (DirectX / Vulkan) | Metal | Notes |
|---|---|---|
| `R8_UNORM` / `VK_FORMAT_R8_UNORM` | `.r8Unorm` | |
| `R8G8_UNORM` | `.rg8Unorm` | |
| `R8G8B8A8_UNORM` | `.rgba8Unorm` | |
| `R8G8B8A8_UNORM_SRGB` | `.rgba8Unorm_srgb` | sRGB decode on sample, encode on write to a render target |
| `B8G8R8A8_UNORM` | `.bgra8Unorm` | component order differs from RGBA; a view swizzle or the BGRA format avoids hand swizzling |
| `R8G8B8_*` (24-bit, Vulkan only) | no equivalent | expand to `.rgba8Unorm` with alpha 1 on upload; 3-component 8- and 16-bit formats do not exist in Metal |
| `R16_FLOAT`, `R16G16_FLOAT`, `R16G16B16A16_FLOAT` | `.r16Float`, `.rg16Float`, `.rgba16Float` | |
| `R32_FLOAT`, `R32G32_FLOAT`, `R32G32B32A32_FLOAT` | `.r32Float`, `.rg32Float`, `.rgba32Float` | 32-bit float filtering support depends on hardware: check |
| `R32G32B32_FLOAT` (texture) | no equivalent | expand to `.rgba32Float` |
| `R11G11B10_FLOAT` | `.rg11b10Float` | |
| `R9G9B9E5_SHAREDEXP` | `.rgb9e5Float` | |
| `R10G10B10A2_UNORM` | `.rgb10a2Unorm` | Vulkan `A2B10G10R10_UNORM_PACK32` is this one; `A2R10G10B10` is `.bgr10a2Unorm` |
| `R16_UNORM`, `R16G16_UNORM`, `R16G16B16A16_UNORM` | `.r16Unorm`, `.rg16Unorm`, `.rgba16Unorm` | |
| `R8_SNORM` ... `R16G16B16A16_SNORM` | `.r8Snorm` ... `.rgba16Snorm` | |
| `R8_UINT`, `R16_UINT`, `R32_UINT` and the SINT forms | `.r8Uint`, `.r16Uint`, `.r32Uint`, `.r8Sint` ... | integer textures cannot be filtered |
| `A8_UNORM` | `.a8Unorm` | |
| `B5G6R5_UNORM`, `B5G5R5A1_UNORM`, `B4G4R4A4_UNORM` | `.b5g6r5Unorm`, `.bgr5A1Unorm`, `.abgr4Unorm` (see the header for exact component order) | packed 16-bit formats are Apple-silicon only |

## Depth and stencil

| Source | Metal | Notes |
|---|---|---|
| `D32_FLOAT` | `.depth32Float` | |
| `D16_UNORM` | `.depth16Unorm` | |
| `D32_FLOAT_S8_UINT` | `.depth32Float_stencil8` | |
| `D24_UNORM_S8_UINT` | not available on Apple-silicon GPUs | use `.depth32Float_stencil8` and accept the memory cost; `.depth24Unorm_stencil8` exists only on some older Mac GPUs |
| `S8_UINT` | `.stencil8` | |

## Block-compressed

| Source | Metal | Notes |
|---|---|---|
| BC1 / BC2 / BC3 / BC4 / BC5 / BC6H / BC7 | `.bc1_rgba`, `.bc2_rgba`, `.bc3_rgba`, `.bc4_rUnorm`, `.bc5_rgUnorm`, `.bc6H_rgbFloat`, `.bc7_rgbaUnorm` (+ `_srgb` forms) | support depends on the GPU family; check before relying on it, and keep an uncompressed or ASTC fallback |
| ETC2 / ASTC | `.etc2_rgb8` ..., `.astc_4x4_ldr` ... | ASTC is the native compressed family on Apple GPUs; LDR and HDR variants are separate formats |
| block size | 4x4 texels for BC and ETC2; ASTC block sizes vary | upload sizes are in blocks, not texels: round dimensions up to a block |

## Swizzles and component semantics

- Source APIs let a view remap components (`R,G,B,A` to `A,R,G,B`, or `ONE`/`ZERO`). In Metal use a texture view with `MTLTextureSwizzleChannels`; it is free on hardware that supports it.
- A source format with an `X` or unused channel (`B8G8R8X8`) maps to the RGBA form; force alpha to 1 in the sampler path or the view, not on the data.
- Luminance and luminance-alpha formats do not exist as such: map to `.r8Unorm` / `.rg8Unorm` with a swizzle.
- Typeless source formats map to the typed Metal format plus a view format; create the texture with `pixelFormatView` usage only where you need a reinterpretation (see [lossless-compression-flags](../../cards/lossless-compression-flags.md) for what that flag can cost).

## A table-driven mapping in code (toy)

```swift
// scratch example: a lookup table from a toy source enum to MTLPixelFormat
enum SourceFormat { case r8, rg8, rgba8, rgba8SRGB, bgra8, rgba16F, d32F, bc7 }
func metalFormat(_ f: SourceFormat) -> MTLPixelFormat {
    switch f {
    case .r8: return .r8Unorm;       case .rg8: return .rg8Unorm
    case .rgba8: return .rgba8Unorm; case .rgba8SRGB: return .rgba8Unorm_srgb
    case .bgra8: return .bgra8Unorm; case .rgba16F: return .rgba16Float
    case .d32F: return .depth32Float; case .bc7: return .bc7_rgbaUnorm
    }
}
```

Untested sketch: a real table also records bytes per block, block dimensions, whether the format is filterable, and an expansion rule for the rows above that need one.
