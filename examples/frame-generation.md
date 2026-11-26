# Frame generation with MetalFX: inputs, reprojected motion, pacing

A worked walk-through, written from a working experiment and from Apple's headers. Each statement is tagged by how it is known: **[header]** read in the MetalFX SDK headers (macOS 27 SDK), **[built]** built and run by the authors on one M2-class GPU, **[apple-skill]** from Apple's game-porting skills (Apache-2.0), not exercised by us, **[unverified]**. Names of properties are as in the headers: check them against your SDK before copying anything. All code is scratch code.

## What the interpolator does, and does not

Given two frames, it produces **one** in-between frame. **[header]** The interface has no "position between the frames" parameter, so you cannot ask for one-third or two-thirds. Doubling a steady rate (R shown at 2R) is what it fits (inference from the header fact above).

## 1. Setup: the descriptor

Fixed at creation **[header]**:

- Pixel formats for colour, output, depth, motion and an optional UI texture. Each must equal the format of the texture later assigned.
- `inputWidth` / `inputHeight`: the size of the **depth and motion** textures. `outputWidth` / `outputHeight`: the size of the **output colour**. So depth and motion can be at render resolution while colour and output are at display resolution.
- An optional paired temporal scaler.
- Whether the client supplies the previous colour texture (default yes); when no, the interpolator keeps it.
- Creation is from a device, or from a device plus a Metal 4 compiler for the Metal 4 form; support is queried separately for the two.

Minimum texture usage per input is published as read-only properties (`colorTextureUsage`, `depthTextureUsage`, ...). Read them and set at least those bits; do not hard-code flags. **[header]**

What we ran **[built]**: 16-bit float colour in and out, 32-bit float depth, a two-channel 16-bit float motion texture, depth and motion at render size, colour at the size of the frame being interpolated, depth not reversed. In our test (the older, non-Metal-4 form), the first two encodes after a history reset returned the new frame unchanged: do not judge the output from those; the count may differ by OS version.

## 2. Per-frame inputs and their conventions

All **[header]** unless marked.

| Input | Convention |
|---|---|
| `colorTexture`, `prevColorTexture` | the new frame; what `colorTexture` held at the previous encode (unless history is reset or the interpolator manages it) |
| `depthTexture`, `motionTexture` | at the descriptor's input size |
| `outputTexture` | **private storage** |
| `motionVectorScaleX` / `Y` | multiply the motion texture's values into pixels. With scale 1.0 a vector points from a pixel to **where that pixel was in the previous colour texture**, in pixels, origin upper-left. An object that moved down and right by 10 pixels has motion (-10, -10) |
| `deltaTime` | seconds between the two frames |
| `nearPlane`, `farPlane`, `fieldOfView`, `aspectRatio` | field of view is **vertical, in degrees**; aspect is width / height |
| view and projection matrices (newer SDK) | two identity matrices mean "not supplied"; the projection's depth range must agree with `depthReversed` |
| `depthReversed` | **default is true** (zero is far). A conventional 0-near, 1-far buffer needs `false` |
| `jitterOffsetX` / `Y` | the sub-pixel offset used for the colour input, in pixels |
| `shouldResetHistory` | scene-change flag; when false you guarantee the previous colour is really the previous frame |
| `uiTexture`, `uiTextureComposited` | a separate UI layer to overlay, or colour with UI already composed from which the interpolator separates the UI |
| content rectangle and offsets, distortion texture, optional fence | process a sub-rectangle (outside it the output is a copy of the colour input) |

Work is encoded into a command buffer that the caller commits. The UI-texture route is documented in the header but **was not used by us**: our HUD was handled by interpolating the scene before the HUD and taking HUD pixels from the real frame (a mask of the pixels the HUD passes changed). **[built]**

## 3. Motion vectors from depth and the camera

If the application writes no motion buffer, you can derive camera-only motion from depth. The math we used **[built]**, for each pixel of the depth buffer:

1. Pixel centre to UV: `uv = (x + 0.5, y + 0.5) / size`, origin upper-left.
2. UV and depth to current clip space: `ndc = (2u - 1, 1 - 2v, d, 1)` with Metal's 0-to-1 depth (flip y: UV grows downward, NDC upward).
3. Reproject: `p = ViewProjPrev * inverse(ViewProjCur) * ndc`, then divide by `p.w` (write zero motion where `p.w <= 0`: the point is behind the previous camera).
4. Back to UV: `uv_prev = (0.5 + 0.5 p.x, 0.5 - 0.5 p.y)`.
5. Motion = `uv_prev - uv` (points to where the pixel **was**). Store it in UV units with `motionVectorScaleX = width`, `motionVectorScaleY = height` of the colour being interpolated, or store pixels with scale 1. Either satisfies the convention above.

**A trap about depth conventions:** `ndc.z` must be in the clip-space depth convention of the projection matrix you pass, not simply the depth buffer's value. If the projection came from a renderer whose clip z runs from -1 to 1 and a viewport transform maps it to 0..1, convert back (`2d - 1`) before the inverse; likewise if the buffer is reversed. The kernel below is right only when the projection itself maps to 0..1 and is not reversed (the only case we exercised).

**Precision:** compute `ViewProjPrev * inverse(ViewProjCur)` once on the CPU in double precision and pass the single product; inverting a view-projection with a distant far plane in single precision on the GPU loses accuracy. The kernel below takes the product as one matrix.

A toy compute kernel for steps 1 to 5 (written from the math above; compiles, not run as a pipeline):

```metal
#include <metal_stdlib>
using namespace metal;

struct ReprojParams {
    float4x4 curToPrev;        // ViewProjPrev * inverse(ViewProjCur), computed on the CPU in double precision
    uint2    size;             // size of the depth texture = the descriptor's input size (the motion texture must match)
};

kernel void camera_motion(depth2d<float, access::read> depth [[texture(0)]],
                          texture2d<float, access::write> motion [[texture(1)]],   // rg16Float, UV units
                          constant ReprojParams &P [[buffer(0)]],
                          uint2 gid [[thread_position_in_grid]])
{
    if (gid.x >= P.size.x || gid.y >= P.size.y) return;
    float2 uv = (float2(gid) + 0.5) / float2(P.size);
    float d = depth.read(gid);
    float4 ndc = float4(2.0 * uv.x - 1.0, 1.0 - 2.0 * uv.y, d, 1.0);
    float4 prev = P.curToPrev * ndc;                       // current clip -> previous clip
    if (prev.w <= 0.0) { motion.write(float4(0.0), gid); return; }   // behind the previous camera: no valid motion
    prev /= prev.w;
    float2 uvPrev = float2(0.5 + 0.5 * prev.x, 0.5 - 0.5 * prev.y);
    motion.write(float4(uvPrev - uv, 0.0, 0.0), gid);      // pass motionVectorScaleX/Y = width/height
}
```

Rules we learned **[built]**:

- Use the projection that produced the depth buffer, unmodified, and the same one for both frames unless the field of view changed.
- If the application already keeps the previous view matrix, take both matrices from one frame's data rather than keeping host-side history: it cannot drift by a frame.
- Sky (far-plane pixels) still gets valid rotation-only motion; it looked right.
- With a **jittered** renderer, remove the jitter from both frames' projections before step 3 so the vectors carry camera motion only, and pass the jitter separately. **[unverified]**
- Alternative on the newer SDK: hand over the two matrices and let the interpolator derive camera motion. We tried it once: slightly higher cost than our own motion pass, no measured gain, picture not compared. **[built]**

### Where camera-only motion is wrong

All **[built]**:

- **Moving objects** get the camera's motion, which is wrong for them: a slow crossing character is soft at its edges and fast motion toward the camera smears badly. The interpolator's own flow estimate helps slow motion, not fast.
- **Things without depth** (particles, glows, transparent effects) take the motion of what is behind them: they fade, ghost or vanish in generated frames, which reads as flicker.
- **Disocclusion:** a jagged band where background appears from behind a near edge during a turn.
- **Near thin geometry under parallax** (foliage) loses shape for a few frames.
- **Large changes** (cuts, the fastest swings): the interpolator returned the new frame as-is. A safe fallback, and it means generation does not hide a cut.
- **More than one camera in the frame** (an environment-probe or shadow camera through the same structure): picking the first found gave the wrong one on most frames. Identify the main camera by a property (its far plane, its target size), not by order.
- A moving-object test (compare reprojected depth with the previous depth and zero the motion where they disagree) is needed, and a naive one also zeroes thin scenery. We did not finish a good one.

## 4. Pacing and present

For a game rendering at R frames a second, shown at 2R **[built]**:

- After real frame N is rendered, generate the in-between frame from N-1 and N. Present the **generated** frame first, hold it half a real period, then present real frame N. Added latency is at least half a real period plus the generator's GPU time, by construction.
- The generated frame needs its own drawable and its own present; the real frame's present is delayed, not dropped. We used the drawable's "present after minimum duration" for the half-period hold and separate command allocators for the two presents.
- The generator's GPU work adds to the real frame's. If the real frame has no room for it within its period, the source rate falls below R and the output is neither R nor 2R.

Apple's documented pattern **[apple-skill]**: a dedicated present thread that encodes the interpolation, acquires a drawable for the generated frame and one for the real frame; a separate pacing thread on an absolute high-resolution timer firing at about 48 % of the frame interval; a shared event gating the second present; three drawables on the layer; at most two frames in flight. Cite it as Apple's reference design; ours was simpler (minimum-duration presents) and we did not compare the two for evenness.

### What goes wrong, and how to see it

All **[built]**:

| Problem | What it is | How to detect, or what to do |
|---|---|---|
| **Slips** | a real frame arrives late, so its generated frame would be shown after its moment | from presented timestamps (the drawable's presented handler): intervals should alternate at half the real period; count intervals over 1.5 half-periods; log generated against real per interval |
| **The spiral** | late frames only stop the generated frame from being *shown* while the generator still *runs*, so the work makes the next real frame later still | stop the generator's work, not only the present, on the first late frame. It shows as generated frames made far exceeding generated frames shown while the real-frame interval rises |
| **Flapping** | resuming as soon as frames are "on time" restarts the overload, because at a frame cap every frame looks on time | resume only when the real frame's GPU time plus the generator's measured cost fits the period with margin, for a run of frames; lengthen the wait if it stops again soon. It shows as many stop/resume transitions per few hundred presents |
| **Uneven cadence** | the source alternates between one and one-and-a-half periods, so the midpoint frame lands at a third or two thirds of the long gap | without a "moment" parameter the only remedy is holding a real frame longer (more latency). It shows as two peaks in a histogram of real-frame intervals |
| **Queued presents** | at a cap where frames finish faster than presents leave, finished frames pile up and latency grows to several periods | measure enqueue-to-screen, not only frame rate |
| **Headless or occluded windows** | behave differently from a visible full-screen window | pacing tests need a real window |
| **The first seconds after a load** | a run that ends a minute after a load can miss a stall that builds later | test through a real load and several minutes |

## 5. Cautions: things that failed

All **[built]** unless noted: one experiment on one M2-class GPU.

- **Generation from an uncapped or high-rate source:** no generated frame fits; the real frame just gets slower. It only makes sense from a capped, steadily held lower rate.
- **Lowering render resolution to make room** made things worse in one case; cause not explained. It may not help.
- **"Stop while frames drop" with a resume delay that doubles on every stop** showed fewer frames on a route that was fine: the back-off is better grown only when it actually flaps.
- **Pacing on GPU completion** (waiting for the previous frame's GPU work) did not cut latency: the frames were finished and waiting for the display.
- **Feeding measured frame time instead of the nominal period** as `deltaTime`: no visible or measured change.
- **Generator on a second command queue beside the next frame:** picture right, no clean timing verdict.
- **Judging from offline captures:** capturing slows the app and changes its motion; frame content at a frame number differed between runs. Compare a generated frame with its own neighbours, not across runs.

## 6. What to cite

- The MetalFX frame-interpolator, temporal-scaler and spatial-scaler headers and their Metal 4 counterparts (property names and the motion convention come from their comments).
- Apple's MetalFX documentation (frame interpolation, temporal antialiasing and upscaling sample).
- Apple's game-porting skills (Apache-2.0): the frame-interpolation skill with its present-thread reference, and the temporal-upscaler skill. Quote briefly with attribution ([tools](../tools/README.md#apples-game-porting-toolkit-skills)).
- `CAMetalLayer` and drawable-presentation documentation for presented handlers and minimum-duration presents.

## What we cannot back

Exact required usage bits for any texture; the UI-texture route; jittered inputs to the interpolator; pairing with a temporal scaler; the distortion texture; whether a content rectangle lowers the cost; depth conventions other than 0..1 not reversed; the evenness of Apple's present-thread pacing against a simpler scheme; anything on hardware other than one M2-class GPU.
