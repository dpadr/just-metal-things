# In-app tooling patterns

Small patterns that sit **inside** the app being measured, with scratch Swift implementations. Each is a design plus the smallest code that shows it. All code is scratch written for this repository, **type-checked against the macOS 27 SDK but not run** unless a line says otherwise: check it on your toolchain.

| Pattern | Purpose | Companion tool |
|---|---|---|
| [1. In-run A/B switching](#1-in-run-ab-switching) | both arms in one run | [`ab/abphase.py`](../ab/abphase.py), [`ab/abstats.py`](../ab/abstats.py) |
| [2. Hot-swapping a shader library](#2-hot-swapping-a-shader-library) | iterate on shaders without relaunching | |
| [3. Pass dumps and frame maps](#3-pass-dumps-and-frame-maps) | know the frame's construction | [`trace/passdump_summary.py`](../trace/passdump_summary.py), [templates/frame-map.md](../../templates/frame-map.md) |
| [4. A still at a fixed frame](#4-a-still-at-a-fixed-frame) | pixel-compare two builds | [`bench/pixdiff.py`](../bench/pixdiff.py) |
| [5. Warm-up runs and pipeline archive harvesting](#5-warm-up-runs-and-pipeline-archive-harvesting) | cold against warm; no first-use hitches | |

## 1. In-run A/B switching

**Design.** The app flips one switch every N frames (a phase) in ABBA order: phases 0 to 3 are A, B, B, A, then repeat. Both arms share the launch, load, heat and route. Per phase the app logs counters; an analysis pairs adjacent opposite phases ([method/measuring.md](../../method/measuring.md#2-small-effects-pairs-medians-intervals)).

Rules that make it valid:
- The switch needs to be **safe to flip mid-run** (no state that needs a reload); anything else is a run-versus-run comparison.
- Dropping the first frames of each phase (the switch takes a moment to apply, caches refill).
- The phase length should not match a period in the route (see [scenelock.py](../ab/scenelock.py)); change it or the order if one arm keeps landing on the same scene.
- Running an **A/A** (no switch set) through the same code path and report its spread.
- Log per frame: frame number, frame time and GPU time (commit feedback); an `arm` column is ignored by `abphase.py`, which takes the arm from the schedule. Also log the arm; then `abphase.py blocks` makes the blocks CSV.

```swift
// scratch: the arm of each frame, ABBA by phase
struct ABSwitch {
    let phaseFrames: Int       // N
    let skipFrames: Int        // frames at the start of a phase to leave out of the counters
    private(set) var frame = 0

    var phase: Int { frame / phaseFrames }
    var isB: Bool { let p = phase % 4; return p == 1 || p == 2 }       // A B B A | A B B A ...
    var counted: Bool { frame % phaseFrames >= skipFrames }

    mutating func tick() { frame += 1 }
}

// per frame:
//   let arm = sw.isB ? variantB : baseA          // flip the switch BEFORE encoding the frame
//   ... encode, measure ...
//   if sw.counted { log("\(sw.frame),\(frameMs),\(gpuMs)") }
//   sw.tick()
```

Per-arm counters worth logging: frame time, GPU time from commit feedback, passes and draws (to catch a switch that changes the work), submit CPU time, and the GPU state samples that [`ab/splitstate.py`](../ab/splitstate.py) splits by phase.

## 2. Hot-swapping a shader library

**Design.** Load the compiled library from a file path at launch, poll its modification time once per frame (or a second), and on change build the new library, rebuild only the pipelines whose functions changed, and swap them **at a frame boundary**. Keep the old pipelines alive until the frames in flight that use them finish. Failed builds keep the old library and print the compiler's message.

```swift
import Metal

final class LibraryWatcher {
    let url: URL
    private(set) var library: MTLLibrary
    private var stamp: Date?

    init(device: MTLDevice, url: URL) throws {
        self.url = url
        self.library = try device.makeLibrary(URL: url)
        self.stamp = Self.modified(url)
    }
    private static func modified(_ url: URL) -> Date? {
        (try? FileManager.default.attributesOfItem(atPath: url.path))?[.modificationDate] as? Date
    }
    /// Call once per frame, before encoding. Returns a new library when the file changed and compiled.
    func pollForChange(device: MTLDevice) -> MTLLibrary? {
        guard let m = Self.modified(url), m != stamp else { return nil }
        stamp = m
        do { let lib = try device.makeLibrary(URL: url); library = lib; return lib }
        catch { print("hot swap: keeping the old library: \(error)"); return nil }
    }
}
// on a new library: for each cached pipeline whose function name exists in it,
// build the new pipeline (off the render thread), then replace the dictionary entry at the next frame boundary.
```

Use it for shader experiments, **not for measurements**: compiles run beside the frame, caches are cold after a swap, and the swap moment perturbs timing.

## 3. Pass dumps and frame maps

**Design.** Wrap pass creation in one place and write one row per pass for **one frame** (or two): name or label, kind (render, compute, blit), size, attachment formats, load and store actions, draws or dispatches, queue, what it reads from earlier passes, why the pass ended. That is the input to [templates/frame-map.md](../../templates/frame-map.md) and to [`passdump_summary.py`](../trace/passdump_summary.py).

The sketch below records colour attachments only: **add depth and stencil** (their load and store carry much of the traffic) and map store actions other than store and dont-care (multisample resolve, unknown-until-end) explicitly rather than as "store". Cautions: a dump frame is slow (its times are upper bounds); label encoders so traces are readable; resources shared in memory (heap aliasing) must be recorded by their **Metal-level** identity, not by source addresses.

```swift
// scratch: record a render pass as it is created
struct PassRecord { var name, kind: String; var w = 0, h = 0; var formats: [String] = []
                    var load: [String] = [], store: [String] = []; var draws = 0, queue = 0; var endedBy = "" }
var dump: [PassRecord] = []

func formatName(_ f: MTLPixelFormat) -> String {   // extend for the formats you use
    switch f { case .rgba8Unorm: return "rgba8Unorm"; case .bgra8Unorm: return "bgra8Unorm"; case .rgba16Float: return "rgba16Float"
               case .depth32Float: return "depth32Float"; case .rg11b10Float: return "rg11b10Float"; default: return "\(f.rawValue)" } }

func recordRender(_ d: MTLRenderPassDescriptor, label: String, queue: Int) {
    var r = PassRecord(name: label, kind: "render"); r.queue = queue
    for i in 0..<8 {
        guard let a = d.colorAttachments[i].texture else { continue }
        r.w = a.width; r.h = a.height; r.formats.append(formatName(a.pixelFormat))   // print names: the summary counts unknown formats as 4 bytes
        r.load.append(d.colorAttachments[i].loadAction == .load ? "load" : d.colorAttachments[i].loadAction == .clear ? "clear" : "dontcare")
        r.store.append(d.colorAttachments[i].storeAction == .dontCare ? "dontcare" : "store")
    }
    dump.append(r)          // increment draws in your draw wrapper; set endedBy where you end the pass
}
// write as TSV (header: pass name kind width height formats load store draws queue ended_by)
```

## 4. A still at a fixed frame

**Design.** At frame N, copy the final texture to a shared buffer with a blit, wait, write a PPM. The app needs to be **deterministic enough** that frame N of two builds shows the same content: fixed inputs, a fixed clock, seeds, no dynamic resolution. Otherwise compare a generated frame with its own neighbours, never across runs. The render target must be blit-copyable (not framebuffer-only). **Prerequisite, not nicety:** a fixed clock and fixed inputs; in one picture check the unchanged build differed from its own repeat as much as from the changed one, which made the comparison useless. The sketch assumes a four-bytes-per-pixel 8-bit format; 10-bit and float targets need conversion first.

```swift
func writeStill(texture: MTLTexture, device: MTLDevice, queue: MTLCommandQueue, path: String) {
    let w = texture.width, h = texture.height, bpr = w * 4
    let buf = device.makeBuffer(length: bpr * h, options: .storageModeShared)!
    let cb = queue.makeCommandBuffer()!, blit = cb.makeBlitCommandEncoder()!
    blit.copy(from: texture, sourceSlice: 0, sourceLevel: 0, sourceOrigin: MTLOrigin(x: 0, y: 0, z: 0),
              sourceSize: MTLSize(width: w, height: h, depth: 1), to: buf,
              destinationOffset: 0, destinationBytesPerRow: bpr, destinationBytesPerImage: bpr * h)
    blit.endEncoding(); cb.commit(); cb.waitUntilCompleted()
    let p = buf.contents().assumingMemoryBound(to: UInt8.self)
    var out = Data("P6\n\(w) \(h)\n255\n".utf8)
    let bgra = texture.pixelFormat == .bgra8Unorm
    for i in 0..<(w * h) { let o = i * 4; out.append(contentsOf: bgra ? [p[o + 2], p[o + 1], p[o]] : [p[o], p[o + 1], p[o + 2]]) }
    try! out.write(to: URL(fileURLWithPath: path))
}
```

Then `python3 tools/bench/pixdiff.py a.ppm b.ppm` (exit 2 on a constant image).

## 5. Warm-up runs and pipeline archive harvesting

**Design.** Pipeline compilation is the biggest source of "first-seen" hitches and of cold-versus-warm differences. Two runs:

1. **Harvest run:** play the route once with an archive attached; every pipeline built is added to the archive, which is serialized at the end.
2. **Use run:** launch with the archive; pipelines load instead of compiling.

For measurements, say which: a **cold** run (no archive, a cleared system shader cache) measures what a first-time player sees; a **warm** run measures steady state. Do not compare a cold arm with a warm arm. A pipeline produced by specialization may not be captured by an archive serializer (see [whole-pipelines-for-hot-shaders](../../cards/whole-pipelines-for-hot-shaders.md)); check what actually landed in the archive.

```swift
// scratch, Metal 3 binary archive (Metal 4 splits the flow: its archive type only looks pipelines up, and a separate serializer object given to the compiler harvests them; check the SDK)
let desc = MTLBinaryArchiveDescriptor()
desc.url = FileManager.default.fileExists(atPath: archiveURL.path) ? archiveURL : nil   // load if it exists
let archive = try device.makeBinaryArchive(descriptor: desc)

let pd = MTLRenderPipelineDescriptor()   // ... as usual ...
pd.binaryArchives = [archive]            // lookups hit the archive first
try archive.addRenderPipelineFunctions(descriptor: pd)   // harvest: add what you build
let pso = try device.makeRenderPipelineState(descriptor: pd)

// at the end of the harvest run:
try archive.serialize(to: archiveURL)
```

Keep the archive beside the build that produced it: an archive from a different compiler or OS version may be ignored or rejected silently, so log whether pipelines loaded from it.
