# Start here

This is one approach that has worked for us, in five steps. It is not the only way; use what fits your project.

## 1. Know the frame's construction

Start by knowing what the frame is made of. Every later number reads more clearly against it.

1. **Capture a frame** (Xcode capture, or the command-line capture: see [capture/README.md](capture/README.md) and [tools/README.md](tools/README.md)).
2. **List its passes in order.** For each: what it renders, its targets (formats, sizes), load and store actions, which queue, and what it depends on (what it reads that an earlier pass wrote, and which resources share memory).
3. **Build a frame map** from that list: [templates/frame-map.md](templates/frame-map.md). It is the dependency reference for everything else: which passes can overlap, which boundaries carry real traffic, which can merge or move.

   ![A toy frame map: six passes in order across a render queue and a compute queue, arrows for what each pass reads, and a note on two targets sharing memory](assets/frame-map-example.svg)
4. Note what the map does not show (for example mesh work that traces leave unlabelled, or compute with no label).

If a capture is not possible, mark the classes in step 3 that depend on the map (boundary-bound, bandwidth-bound, serial stages) as **not checked**, not as healthy.

## 2. Measure the frame

Read these numbers against the frame map, putting each on its pass. The trap beside each is the usual way it misleads.

| Measure | Why | Trap |
|---|---|---|
| Frame interval and its spread | The target; smooth beats fast | Averages hide hitches: read the 95th percentile and late frames |
| GPU busy time against GPU span | Tells GPU-bound from idle-bound | A span (first start to last end) includes idle gaps; it is not busy time |
| Idle gaps and where they sit | Frame start, between passes, at commit seams | A trace makes the CPU commit late, so gaps under a trace are inflated |
| Vertex, fragment and compute time by stage | Names the stage that owns the frame | Mesh and task work may show as unlabelled intervals after its encoder |
| Bandwidth share (loads, stores, texture traffic) | Admits or rules out the traffic cards | Counters are GPU-wide; per-encoder numbers are an attribution |
| Registers and spill of the hottest shaders | Admits the shader cards | Instruction count is not time: spill and register count mattered more in our measurements |
| Clock, power-limited share, temperature | Confounds, reported beside every number | A faster arm that ran cooler is not faster |

Tools and their caveats: [tools/README.md](tools/README.md). A guided version of this step: [capture/README.md](capture/README.md). Measurement method: [method/measuring.md](method/measuring.md).

## 3. Classify

- **Renderer type** (read off the frame map): [renderers/](renderers/README.md) (forward / forward+, deferred, tiled or clustered, visibility buffer, mesh-heavy, compute-heavy, 2D).
- **Hardware:** [hardware/](hardware/README.md) (the Apple GPU family you measured on, and the one you ship to).
- **Bottleneck class** from your numbers: shader-bound, serial stages, boundary-bound, bandwidth-bound, CPU-submit-bound, idle-bound. A frame is usually several; rank them by the milliseconds each explains and say how much is left unexplained.

If clock, power limit or temperature differ between captures, or the machine was paging, fix that first: no other class means much on a confounded run.

## 4. Decision tree

A map from bottleneck to candidate cards, drawn from our own frames. Your frame may call for a different branch.

```
Is GPU busy close to the frame interval?
├─ yes: GPU-bound
│   ├─ A few shaders own the fragment time and sit at the register ceiling or spill
│   │     → whole-pipelines-for-hot-shaders, flag-driven-dispatch-specialization,
│   │       direct-binding, size-optimized-compile, the other MSL-shape cards
│   ├─ Vertex while fragment overlap is near zero on a GPU-bound frame
│   │     → alias-flush-scope, relaxed-barriers-stage-overlap
│   ├─ Bandwidth is a large share of the limiters
│   │     → traffic-trims, lossless-compression-flags, pass-fusion
│   └─ Overdraw high and fragment shaders contain stores, discards or depth writes
│         → hsr-safe-shaders
├─ no: idle-bound or CPU-bound
│   ├─ Gap before the first pass of each frame → encode-ahead, commit-when-the-gpu-runs-dry
│   ├─ Gaps at commit or pass seams with work already committed
│   │     → commit-when-the-gpu-runs-dry
│   ├─ GPU work starts right after its commit; the CPU is the long pole
│   │     → lock-free-submit, suspend-resume-parallel-encoding
│   └─ Isolated long frames that coincide with pipeline creation
│         → whole-pipelines-for-hot-shaders (archives, background compiles)
└─ Composited instead of direct presentation, or drawable waits in the frame
      → a presentation check (see Apple's presentation guidance; [placeholder] card)
```

Each leaf is a short list of cards, and each card has a **detection test** that admits or rules it out before any build. Run the cheap tests first: a card that fails its test costs nothing, and the result is a data point worth recording.

## 5. Test a candidate

1. Write the kill line first: the number below which you stop.
2. Run an in-run A/B in ABBA order (the switch on in phases 1 and 2 of every four), so drift cancels.
3. Run an A/A beside it: the same build against itself, same scenes. Small scenes swung by tens of percent on their own (offline shader-bench A/A, one machine).
4. Report clock, power-limited share and temperature with the verdict.
5. Test in the regime you ship in: a part-of-pipeline speedup that is frame-neutral GPU-bound can matter CPU-bound.
6. A candidate that fails its detection test or its kill line becomes a data point on that card: your shape, and why it did not pay there.

Details: [method/measuring.md](method/measuring.md) and [method/ordering.md](method/ordering.md).
