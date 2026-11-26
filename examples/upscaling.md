# Upscaling with MetalFX: spatial and temporal

Tags as in [frame-generation.md](frame-generation.md): **[header]** read in the SDK headers, **[built]** built and run by the authors on one M2-class GPU, **[apple-skill]** from Apple's game-porting skills (not exercised by us), **[unverified]**. Check property names against your SDK.

## Spatial scaler

**[header]**, used in play **[built]**.

- **Descriptor:** input and output sizes, colour and output pixel formats, and a colour-processing mode (perceptual, linear or HDR; perceptual is the default). The header defines them: **perceptual** = input and output in a perceptual (sRGB-encoded) colour space; **linear** = linear, in the 0-to-1 range; **HDR** = values beyond 0 to 1, with a reversible tone map applied internally. **Pick the mode that matches what the colour texture holds**, or the result is visibly wrong in brightness.
- **Per frame:** the colour texture, the output texture, `inputContentWidth` / `Height` (the used part of the input, for dynamic resolution), an optional fence. Minimum usage flags are published as properties: read them. Encode into a command buffer.
- **No depth, motion, jitter or history:** nothing to reset.
- **Order:** create once per size and format pair (recreate on resize or a format change); render the scene to the input; encode the scaler; draw UI at output resolution on top.
- We used it in place of an application's own upscale pass. Using the application's colour in its own format when it covered the whole input avoided a copy.

Sketch of the setup (type-checks against the macOS 27 SDK; not run):

```swift
import MetalFX

let d = MTLFXSpatialScalerDescriptor()
d.inputWidth = 960;  d.inputHeight = 540
d.outputWidth = 1920; d.outputHeight = 1080
d.colorTextureFormat = .rgba16Float
d.outputTextureFormat = .rgba16Float
d.colorProcessingMode = .hdr                       // a float scene buffer is linear or HDR; use .perceptual only with sRGB-encoded 8-bit colour
guard MTLFXSpatialScalerDescriptor.supportsDevice(device),
      let scaler = d.makeSpatialScaler(device: device) else { /* fall back to your own upscale pass */ return }   // create once per size/format pair; creation returns an optional

// per frame:
scaler.colorTexture = sceneColor           // usage must include scaler.colorTextureUsage
scaler.outputTexture = upscaled            // private storage; usage must include scaler.outputTextureUsage
scaler.inputContentWidth = 960; scaler.inputContentHeight = 540
scaler.encode(commandBuffer: cb)
```

## Temporal scaler

**[header] only; not shipped by us.**

- **Descriptor:** colour, depth, motion and output formats; input and output sizes; optional auto-exposure; an optional dynamic-resolution range (`inputContentMinScale` / `MaxScale` with the content-properties flag); an optional reactive mask; on the newer SDK, flags for output-resolution motion vectors and jittered motion vectors.
- **Per frame:** colour, depth, motion and output; `jitterOffsetX` / `Y`; `motionVectorScaleX` / `Y`; `depthReversed`; `reset` for scene changes; an exposure texture or `preExposure`; reactive mask; content size and offsets.
- **It needs real per-pixel motion and a jittered projection.** With neither available from the application we did not pursue it. Camera-only motion from depth ([frame-generation.md](frame-generation.md#3-motion-vectors-from-depth-and-the-camera)) would give it the same moving-object errors.

From Apple's skill **[apple-skill]**, which we did not verify; attribute it to Apple:

- the output texture needs shader-write usage (it is written by compute);
- the jitter given to the scaler is in pixels, while the shader's own jitter is in clip space with y negated;
- motion vectors must not include jitter;
- apply a negative mip bias at the lower render resolution;
- the jitter sequence needs more phases as the scale factor grows (the count grows with the square of the factor).

## Choosing

(Reasoning, not something we measured. **[unverified]**)

| Situation | Choice |
|---|---|
| No depth or motion available, or UI-heavy or 2D content | spatial |
| Real per-pixel motion and a jittered projection, quality matters more than simplicity | temporal |
| Doubling a steady rate | [frame generation](frame-generation.md) (separate from upscaling; can be paired with a temporal scaler) |

## What we cannot back

Exact required usage bits for any texture; which colour-processing mode a given pipeline needs beyond the header's definitions; anything about the temporal scaler in practice; anything on hardware other than one M2-class GPU.
