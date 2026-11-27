# Tools

What each shows, its cost, and where it misleads. A card's "how to tell which shape you have" names a tool id from here, so you read the caveat before the number. Entries marked **(unverified)** are from general knowledge and were not exercised by the authors; **[placeholder]** means nothing to say yet.

## Apple

| Id | Tool | Shows | Cost / caveat | Where it misleads |
|---|---|---|---|---|
| `mst` | Instruments, Metal System Trace (also `xctrace record --attach`) | per-encoder vertex/fragment/compute intervals, commit-to-start latency, command-buffer submissions, display events | slows the CPU (frames ran at 32 to 38 fps under a plain trace in our runs); needs encoder labels to be readable; temp files to clean up | frame time and CPU waits under a trace are not the app's; mesh and task work appears as unlabelled intervals after its encoder |
| `mst-counters` | the Metal GPU Counters instrument | GPU-wide samples: read/write bandwidth, limiters, occupancy | much heavier than the plain trace (14 fps in our runs); samples are GPU-wide, split among encoders only by overlap | per-encoder numbers are an attribution, not a measurement |
| `shader-profiler` | Instruments' shader profiler and Shader Timeline | per-line or per-function shader cost | samples only while a **GPU counter set** is active: with the counter set set to None you get the shader list but 0 samples and 0 timeline rows ([gotcha](known-issues/shader-profiler-no-samples-without-counter-set.md)); an active counter set slows the app more than a plain trace | a recording with counters is not a timing run |
| `xctrace-export` | `xctrace export --toc`, `--xpath` | any trace table as XML for scripts | large (tens to hundreds of MB a table); schema names come from the table of contents | the "duration" column can carry a second value (latency): read the schema, do not guess |
| `xcode-capture` | Xcode Metal debugger / GPU frame capture | every call, resource and pipeline of a frame; per-pass timing | traces of 6 to 8 GB for a heavy frame; hung with two Metal 4 queues; could not profile some mesh pipelines | a captured frame is replayed, not the live frame |
| `gpucapture`, `gpudebug` | command-line capture and trace inspection (macOS 27) | the same trace without Xcode; scripted browsing and resource fetch | the process must be launched with capture enabled; replay needs the same GPU family | as `xcode-capture` |
| `hud` | Metal performance HUD (`MTL_HUD_ENABLED`; `MTL_HUD_LOG_ENABLED` is marked deprecated in favour of `metalperftrace`; `MTL_HUD_ENCODER_TIMING_ENABLED` is only available if the app does not use the counter sample buffer) **(unverified)** | frame rate, frame and GPU time, memory, direct against composited presentation, per-encoder GPU time | can be set before the first device is created (the man page also lists an Info.plist key, a default and enabling it in a running process); needs a window | its GPU time is a span: a second opinion, not a busy-time source |
| `validation` | Metal validation (`MTL_DEBUG_LAYER`, `MTL_SHADER_VALIDATION`, load/store action indicators) | API misuse; shader memory errors; needless loads and stores painted on screen | API layer cheap, shader validation costly | we avoided timing anything with it on |
| `archives` | `MTL4Archive`, the pipeline data-set serializer | pipelines compiled ahead and loaded at launch; what a whole compile produces | the archive key includes descriptor details; check an archive actually serves the next launch | a warm system cache hides compile cost: test from a cold one |
| `powermetrics` | `powermetrics`, IOReport | GPU frequency and power-state residency, energy, die temperature | `powermetrics` needs root | a faster arm that ran cooler is not faster |
| `spindump` | `spindump`, `sample` | call stacks of every thread; a stackshot of a frozen process | stackshots are slow and large | a sample is a moment, not a profile of the frame |
| `commit-feedback` | `MTL4CommitFeedback` GPU start/end; timestamp counter heaps per encoder | GPU span per commit or per encoder, from inside the app, no tool attached | counter sampling changes scheduling a little | a span, not busy time; an encoder's span includes waiting |
| `shader-statistics` | the compiled library, through a disassembler or the pipeline's reflection | registers, spill and instruction counts per shader | offline; the compiled binary must be extracted | instruction count is not time: spill and registers first |

## Included tools

Standalone, standard-library Python (3.9+) and two Swift sketches. Inputs are plain files (CSV, TSV, MSL source, PPM images). Each tool's header explains its input and output. Self-checks on synthetic data: `python3 -m unittest discover tools/tests`.

| Tool | Does | Input |
|---|---|---|
| [`ab/abstats.py`](ab/abstats.py) | Paired A/B statistics: per-pair differences (ABBA pairing), median, t and bootstrap intervals, percent change, pairs needed for a target difference; `--aa` for the noise floor | blocks CSV (`block,arm,<metrics>`) |
| [`ab/splitstate.py`](ab/splitstate.py) | Splits a 1 Hz clock/power log by block: busy share, MHz, M cycles per frame, mJ per frame, temperature | blocks CSV with times, state CSV |
| [`ab/scenelock.py`](ab/scenelock.py) | Checks whether an arm is locked to a scene (chi-square on the arm-by-scene table) | blocks CSV with a `scene` column |
| [`ab/loadguard.py`](ab/loadguard.py) | Samples other processes' CPU with `top` and flags blocks spoiled by background load (threshold and duration) | blocks CSV with epoch times |
| [`trace/gaps.py`](trace/gaps.py) | Per frame: span, busy (union), idle inside the frame, idle at frame start, largest gaps | encoder intervals CSV |
| [`trace/stage_overlap.py`](trace/stage_overlap.py) | Share of each pass's vertex time that runs beside earlier passes' fragment time | stage intervals CSV |
| [`shader/msl_census.py`](shader/msl_census.py) | Counts calls and the textual patterns the cards describe (flush, NaN chains and guards, trunc before int, flat index, loop-carried flags, subscripted stores) | `.metal` files or directories |
| [`shader/compiled_census.py`](shader/compiled_census.py) | Ranks compiled-shader statistics: spill first, then registers, then time; share of time at the register ceiling | stats TSV/CSV (`shader,registers,spill_bytes,instructions,time_us`) |
| [`trace/xctrace_export.py`](trace/xctrace_export.py) | `xctrace` helper: list a trace's tables, export one to TSV (resolves the XML's `ref` repeats at any depth, warns on unresolved ones). Run once on one existing trace: three small tables exported (one empty by nature) | a `.trace` |
| [`bench/boundarybench.swift`](bench/boundarybench.swift) | Pass-boundary cost on synthetic content: merged against split passes (additive blending, so hidden-surface removal cannot skip work in the merged pass), both orders. Built and run once on a tiny case; numbers are not evidence about any application | none |
| [`bench/pixdiff.py`](bench/pixdiff.py) | Image compare with a **constant-reference guard**: exits 2 if either image is constant | PPM/PGM or raw RGBA |
| [`bench/shaderbench.swift`](bench/shaderbench.swift) | Offline shader bench sketch (built and run on a tiny synthetic pair: A/A, a heavier variant, a constant variant that trips the guard): base against variant on the same synthetic draw, both orders, pixel compare, constant-reference guard. **See [bench/README.md](bench/README.md) for what a real bench adds and the status.** | two `.metal` files |
| [`queue/jobqueue.py`](queue/README.md) | A file-based work queue: one run at a time, lanes (run, build, quick, user, remote), gates, holds, then-wait, needs-file, doctor | shell commands |
| [`ab/abphase.py`](ab/abphase.py) | In-run A/B phase schedule (ABBA) and per-frame log to blocks CSV | frames CSV |
| [`trace/passdump_summary.py`](trace/passdump_summary.py) | Passes, draws and estimated attachment load/store traffic from a pass dump | pass dump TSV |
| [`inrun/`](inrun/README.md) | Patterns inside the app (A/B switching, hot-swap, pass dumps, stills, pipeline archives) with scratch Swift sketches | (design) |

One typical flow: log blocks and state during an in-run A/B, run `splitstate.py` then join its columns with your frame-time columns by block, check `scenelock.py`, then `abstats.py` (and an A/A run through the same path).

## Tool ids used by the cards

A card's detection test names a tool id. Ids defined in the tables above (`mst`, `mst-counters`, `commit-feedback`, `spindump`, `shader-statistics`, `passbench`, `overdraw-bench`) are not repeated. The rest:

| Id | What it is |
|---|---|
| `pairbench` | an offline bench that times two shader variants on the same draws in both orders with a pixel compare ([bench/shaderbench.swift](bench/shaderbench.swift), [bench/README.md](bench/README.md)) |
| `in-run-ab` | an in-run A/B with ABBA phases and an A/A ([ab/abphase.py](ab/abphase.py), [ab/abstats.py](ab/abstats.py), [inrun/README.md](inrun/README.md)) |
| `pass-dump` | a per-pass dump from the application: attachments, loads and stores, draws, why each pass ended ([trace/passdump_summary.py](trace/passdump_summary.py), [inrun/README.md](inrun/README.md#3-pass-dumps-and-frame-maps)) |
| `stage-reader` | a reader of a trace's stage-interval table ([trace/stage_overlap.py](trace/stage_overlap.py), [trace/gaps.py](trace/gaps.py)) |
| `wait-ledger` | a record of which thread waits on what, per frame, built from stack samples (`spindump`, `sample`) or the application's own counters |

## Planned tools

| Id | Purpose |
|---|---|
| `passbench` | a one-queue / two-queue bench for barrier, fence, order and overlap costs (the pass-boundary sketch is `boundarybench`) |
| `framemap` | the dependency graph of a frame built from a pass dump (see [templates/frame-map.md](../templates/frame-map.md)) |
| `overdraw-bench` | layered quads with toy shaders of different kinds ([example](../cards/hsr-safe-shaders.md)) |
| `xctrace` converters | scripts that turn the exported tables into the CSV inputs above (encoder intervals, stage intervals) |

## Third-party

| Id | Tool | Shows | Cost / caveat |
|---|---|---|---|
| `applegpu` | dougallj/applegpu disassembler | the instructions a compiled shader really runs; register use | offline; instruction count is not time |
| `metal-benchmarks` | philipturner/metal-benchmarks | hardware numbers to compare against | other people's measurements on other chips: check the chip |
| `spirv-cross` | SPIRV-Cross as a command-line tool | the MSL a translator would emit for a given SPIR-V, to look for the patterns on the cards | options change the output a lot; record them; emitted MSL says nothing about cost by itself |
| `asahi-docs` | Asahi Linux GPU documentation | how the hardware works underneath the API | reverse-engineered, driver-side view; not a statement about Apple's driver |
| `renderdoc` | RenderDoc | a frame on another platform's API, to compare against | no Metal capture **(unverified for any given port)** |
| `moltenvk-debug`, `kosmickrisp-debug` | configuration and logging of the Vulkan-on-Metal layers | what a layer turned a call into | **[placeholder]** |

Projects that emit MSL (SPIRV-Cross, MoltenVK, KosmicKrisp, Metal shader converter, DXMT, binary translators): check your own emitted MSL against the shape cards. This repository makes no claim about what any of them emits.

## Apple's Game Porting Toolkit skills

Apple's `game-porting-skills` plugin for Claude Code (`apple/game-porting-toolkit`, Apache-2.0; read at version 1.0.0-beta.1). Install, from the plugin's own instructions (an install is the human's decision):

```
claude plugin marketplace add apple/game-porting-toolkit
claude plugin install game-porting-skills@game-porting-toolkit
```

| Where in the triage | Skill | What to take from it |
|---|---|---|
| Capture | `using-gpucapture`, `using-gpudebug` | command-line capture of a frame and scripted trace inspection (macOS 27) |
| Before measuring | `using-metal-validation` | API and shader validation; load/store indicators for needless loads and stores |
| Presentation class | `presenting-metal-drawables`, `setting-up-macos-window` | drawable wait/signal sequence, direct against composited presentation |
| Barrier and overlap cards | `managing-metal4-synchronization` | barrier and fence forms, visibility options |
| Traffic, compression, residency | `managing-metal4-resources`; the tile-based GPU reference in `translating-to-metal4-api` | storage modes, residency sets, usage flags and compression |
| Pipeline cards | `creating-metal4-shader-pipelines` | flexible pipelines, specialization, archives, function constants |
| API lookups for any card | `translating-to-metal4-api` | Metal 3 to 4 and cross-API tables, suspend/resume, argument tables |
| Upscaling and frame interpolation | the two MetalFX skills | integration steps and present-thread pacing |
| A whole port | the `porting-assistant` agent and the porting-methodology skills | outside this repository's scope |

**Our read:** useful as Apple's API reference and checklists (what the calls are, what validation catches, how presentation must be wired). Thin on shader and performance guidance: nothing on register pressure, spill, occupancy or hidden-surface removal for shader authors, and no costs attached to the pipeline or barrier choices it describes. An API form being documented does not mean it is cheap.

**Positioning:** the plugin says how to call the API correctly; the cards say which choices cost time on which frames and hardware, and how to test. Cards link to the relevant skill for the API form rather than restating it, and copy none of its files.
