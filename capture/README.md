# Guided capture and diagnosis

The path in [START-HERE.md](../START-HERE.md), sketched as something runnable. **Outline only: none of these tools exists as one packaged tool yet.** A script set, or an agent skill wrapping it, would take a renderer from "nothing measured" to a report that names its bottlenecks and the cards to read.

## Steps

0. **Frame map.** Capture one frame and build the pass list ([templates/frame-map.md](../templates/frame-map.md)); every later step is read against it.
1. **Preflight.** Hardware and OS recorded; machine settled (load, free memory, paging, power source, temperature); the app reaches a repeatable scene (parked camera or a short route); encoder labels on if the engine can set them. Stopping with a reason if a gate fails worked for us.
2. **Capture A: no tool attached.** 30 to 60 s with the app's own counters (GPU start/end per commit, per-encoder timestamps) or the performance HUD log: frame interval, GPU span, presentation mode. The only capture whose frame times we trust.
3. **Capture B: plain Metal System Trace, 3 s, by attach.** Export stage intervals, encoder list, command-buffer submissions, display events. Trusted for the GPU side only.
4. **Capture C, optional: GPU counters, 3 s.** Bandwidth and limiters; slows the app further.
5. **Capture D: a short A/A.** The same build against itself (in-run, or two back-to-back runs): the noise floor every later verdict is read against.
6. **Capture E, optional: shader statistics.** Registers, spill and instruction counts of the shaders that own the fragment time.
7. **Parse, classify, route, write the report.**

## Parsers

| Parser | Input | Gives | State |
|---|---|---|---|
| [gaps.py](../tools/trace/gaps.py) | per-encoder GPU start/end | per frame: span, busy, idle inside the frame, idle at frame start, the largest gaps with the encoder they follow | included; gap *classes* (seam, waiting on encoding) are not classified by it |
| [stage_overlap.py](../tools/trace/stage_overlap.py) | stage intervals (vertex, fragment, compute) | each pass's vertex time and the part beside earlier fragment work | included; per-pass stage times beyond that are not computed |
| [splitstate.py](../tools/ab/splitstate.py) with [abstats.py](../tools/ab/abstats.py) | blocks plus a clock/power log | per arm: busy, MHz, cycles and energy per frame, with paired intervals | included; submit CPU and paging need their own columns |
| [abstats.py](../tools/ab/abstats.py) `--aa` | blocks of one build | the noise floor per metric (per scene if you split the blocks by scene) | included |
| [loadguard.py](../tools/ab/loadguard.py) | other processes' CPU, blocks | blocks spoiled by background load | included; occlusion and paging checks are not |
| [passdump_summary.py](../tools/trace/passdump_summary.py) | a pass dump | passes by size, draws, estimated load/store traffic, why passes ended | included; alias need is not |
| the `xctrace` export to the CSV inputs above | an exported trace table | encoder and stage-interval CSVs | **to be written**: [xctrace_export.py](../tools/trace/xctrace_export.py) exports tables, the converters are not written |

## Classes

| Class | Evidence | Routes to |
|---|---|---|
| CPU-bound | GPU busy well under the frame interval; stage intervals start right after their commit | submit-side cards |
| GPU-bound | busy close to span; work waits milliseconds after commit | shader, overlap and boundary cards |
| Idle at frame start | a gap before the first pass of each frame while the CPU prepares it | encode-ahead; commit timing |
| Idle at seams | gaps at command-buffer or pass boundaries with work already committed | barrier forms, alias-flush scope |
| Serial stages | vertex-while-fragment near zero in a GPU-bound frame | alias-flush-scope, relaxed barriers |
| Bandwidth share high | counters show reads/writes as a large share of the limiters | traffic cards, pass-fusion, compression flags |
| Shader-bound, register or spill pressure | a few shaders own the fragment time and sit at the ceiling or spill | whole-pipelines, flag-driven-dispatch-specialization, direct binding |
| Pipeline compile stutter | isolated long frames that coincide with pipeline creation | archives, background whole compiles |
| Presentation | composited instead of direct; drawable waits in the frame | presentation checklist |
| Confounded | clock, power limit or temperature differ between captures; paging | fix conditions first; no other class is reported |

## The report (`report.md` and `report.json`)

- **Header:** build, scene, hardware, OS, settings, date; conditions for every capture.
- **Frame budget:** interval, GPU span, GPU busy, idle by position, stage split, compute share, each with its source and caveat.
- **Noise floor:** the A/A spread per number.
- **Findings, ranked:** class, evidence, confidence (measured / inferred / not checkable), milliseconds explained.
- **Routes:** per finding, the cards to read with their detection test evaluated (admitted / ruled out / needs capture X).
- **Not looked at:** what the captures could not show, so absence is not read as health.
- **Next step:** one or two cards to test first, each with a proposed kill line.

## Limits

Engines without encoder labels or a pass dump, and iPhone captures, are **[placeholder]**. The flow as written is for a Mac.
