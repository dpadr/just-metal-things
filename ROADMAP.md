# Roadmap

What exists, and what is planned. Items move from here into the tree when they are written. Contributions welcome ([CONTRIBUTING.md](CONTRIBUTING.md)).

## Done

- Start page and frame map, 36 technique cards, renderer and hardware pages, method pages (measuring, ordering), capture flow outline, known issues with a reporting guide, process pages, architecture differences, templates.
- **Tools** (`tools/`): A/B statistics, state splitting, scene-lock and load guards, gap and stage-overlap readers, MSL and compiled-shader censuses, a pixel diff with a constant-reference guard, an `xctrace` export helper, a file-based work queue, in-app patterns; shader and pass benches as Swift sketches (not yet run on real data).
- **Worked examples** (`examples/`): upscaling, frame generation, source-API formats, layouts and patterns.

## In progress

- Testing the Swift bench sketches and the `xctrace` helper on real data; filling placeholder renderer and hardware pages as people contribute data.

## Planned: `learn/` ("Metal on the metal")

A reading path for someone who knows graphics but not Apple's GPUs. Each page is short, concrete, with a diagram and a pointer to the cards where the idea pays.

- **Glossary** (`learn/glossary.md`): one line per term, linked to its concept page.
- **Concept pages:**
  - **TBDR**: tile-based deferred rendering, what the hardware does between a draw and a pixel, why passes and hidden-surface removal matter.
  - **Tile memory**: what lives on chip, load and store actions, imageblocks and tile reads, why a pass boundary costs what it costs.
  - **Residency**: heaps, residency sets, wired memory, what the OS can compress or page and what it cannot.
  - **Hazards**: read-after-write across passes, barriers, fences, events, aliasing and the visibility options.
  - **Async queues**: what runs beside what, ordering across queues, the limits of overlap.
  - **Register pressure and occupancy**: why a few registers more can cost a lot, spill, dynamic allocation on newer families.
  - **DVFS**: the clock governor, power limits and heat, why cycles and energy per frame are the honest measures.
- Each concept page ends with "where this shows up": links to cards and the measurement that reveals it.

## Planned: an interactive learning app

A small app of **Metal demos, one switch each**, that shows the before and after live: the same scene with and without a technique, side by side or toggled, with a frame-time and (where available) a cycles readout.

Ideas, one demo per switch:

- load/store actions on and off (dont-care against load), with a bandwidth counter
- a pass boundary: one pass against two, on tile-friendly and tile-hostile content
- hidden-surface removal lost to a device store in a fragment shader
- a barrier with alias visibility against device visibility: overlap of two independent passes
- a register-heavy shader whole against specialized, and spill appearing as live values grow
- a flag-carried loop against its specialized rewrite
- a second queue with and without a dependency stall
- an occupancy slider (threadgroup size and register count)
- the governor: a load that lowers its own clock

Requirements: every demo is a scratch example written for the app; a switch changes one thing; the frame shows the cost (time, cycles, bandwidth) so the effect is visible, not asserted. Runs on Mac first; iOS where the demo makes sense.

## Planned: `hardware/benchmarks/`: performance expectations per Apple GPU family

A section of **expectations, not verdicts**: what to roughly expect on each Apple GPU family, so a reader can tell whether their frame is far from normal before building anything. Built on a **shared microbenchmark harness** that anyone can run on their own device and submit results from.

**Each submitted result carries:** device model and memory, OS and Xcode build, the **clock and power state** during the run (clock, share of time power-limited, temperature, AC or battery), the method (what the benchmark does, sizes, repeats, order) and the **A/A spread**. Results without a spread are not accepted. See [method/measuring.md](method/measuring.md).

**Benchmarks to cover:**

| Area | What it measures |
|---|---|
| Fill rate and blend | pixels per second by format and blend state |
| Memory bandwidth | load/store bandwidth; texture sample rate by format and filter |
| ALU | fp32 against fp16 throughput by instruction mix |
| Register occupancy curve | time against registers per thread, and where spill starts |
| Hidden-surface removal | effectiveness, and what defeats it (stores, discard, depth writes) |
| Pass-boundary cost | with cleared tiles against real content (see below) |
| CPU and GPU overheads | command buffer, encoder, draw and dispatch costs on both sides |
| Barriers and fences | cost by form and visibility option |
| Mesh against vertex pipelines | throughput on the same geometry |
| Compute | dispatch overhead and small-dispatch behaviour |
| Reference frames | per renderer type (forward, deferred, tiled, visibility buffer, 2D), a small frame with an expected time |

**Framing, because microbenchmarks mislead about real frames.** Our own synthetic-boundary lesson: on cleared tiles a pass boundary measured nearly free, and a split of a large pass even ran faster than the whole pass, while real content costs more. So every result states its **method and spread**, a boundary result is reported for both cleared and real content, and the page says plainly what a number does not tell you. A microbenchmark result is an expectation to compare your frame against, never a prediction of it.

**First rows** are seeded from existing figures where they can be anonymized, each with the device it was measured on (so far one M2-class Mac). Starting points: the register-ceiling and spill behaviour in [hardware/m1-m2.md](hardware/m1-m2.md), the argument-table call cost, suspend/resume cost, the hidden-surface-removal bench, and the pass-boundary benches ([boundarybench.swift](tools/bench/boundarybench.swift)). Other families (M1, M3 and later, A-series) start as **[placeholder]** rows until someone submits.

Status: a roadmap entry only. Nothing is built yet.

## Later

- More data points on existing cards, especially on hardware other than M2 and on renderer types marked placeholder.
- The Apple bug log as `bugs/` with reduced repros as scratch examples, once reductions exist.
- A diagnosis tool that runs the capture flow and writes the report.
