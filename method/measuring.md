# Measuring without fooling yourself

Most early "wins" and "losses" in a performance project are noise. This page collects what separated them for us. Companion page: [ordering.md](ordering.md).

## 1. What to compare

- **In-run A/B.** One run alternates a switch every N frames, so both arms share the launch, the load, the heat and the route.
- **ABBA order.** The switch is on in phases 1 and 2 of every four, so a drift across the run cancels instead of landing on one arm. Skip the first phases after launch. Watch for a route that repeats with the same period as your phases: the arms then lock to a scene, and one arm always gets the heavy one (with a deterministic clock off, where the app is at frame N depends on how fast the run went). Change the phase length or the order if one arm keeps landing on the same scene.
- **An A/A beside every verdict.** The same build against itself, same scenes. It is the noise floor every difference is read against. Small scenes swung 7 to 39 % by themselves (offline shader-bench A/A, one M2-class Mac). One A/A is not a spread: run it more than once before trusting a small difference. A phase-parity offset can show in one A/A and not reproduce.
- **Score by scene.** Averages across runs mix scenes. Tag each frame (or window) with its scene or route state, compare arms inside each scene, and report each scene. A change can win one scene and lose another; an average hides both.

## 2. Small effects: pairs, medians, intervals

A 0.1 ms effect on a 20 ms frame is 0.5 %: invisible in one run, readable in many pairs.

- **Pair the arms.** Each ABBA block gives one A value and one B value close in time. Work with the **per-pair difference** (B minus A), not two separate means: drift common to both cancels inside the pair.
- **Medians and spread.** Frame times have a long tail (hitches, paging). The median of the per-pair differences is robust; the mean is dragged by one bad frame. Report the 25th to 75th percentile range, and the 95th percentile of frame time separately, because smoothness is a goal of its own.
- **An interval.** For n pairs with per-pair differences d, the mean difference has the interval `mean(d) ± t · σ_d / √n` (t about 1.96 for large n; [tools/ab/abstats.py](../tools/ab/abstats.py) uses the t value for small n). For the **median**, use a bootstrap: resample the pairs with replacement, take the median of each resample, read the 2.5th and 97.5th percentiles. (The median's standard error is about 1.25 times the mean's for normal data, so do not put the mean's standard error around the median.)
- **How many pairs.** To detect a true mean difference of size δ with 95 % confidence and 80 % power you need about `n ≈ (2.8 · σ_d / δ)²` pairs (allow about 1.6 times as many for the median). With σ_d = 0.5 ms and δ = 0.1 ms, n ≈ 197; for 0.05 ms, about 790. Measure σ_d from your A/A first: it tells you whether the question is answerable in the time you have.
- **The A/A is the null.** An A/A interval that excludes zero points to a harness bug (a phase effect, a leak between arms) **or to chance**: at 95 % one A/A in twenty will do it, and one offset we saw did not reproduce. Rerun the A/A before concluding anything.
- **A difference smaller than the A/A spread** is "no measurable difference at this noise floor"; say so and give the floor.

## 3. Stacked changes and order dependence

- Gains do not simply add. Two changes that each help 1 ms may together help 1.4 ms (they use the same slack) or 2.3 ms (one unblocks the other). Measure the stack, not only the parts.
- Order matters. A change that is neutral behind a bottleneck matters once the bottleneck is gone (see [ordering.md](ordering.md)). Re-test a "neutral" change after removing what masked it, and in the regime you ship in.
- ABBA covers both directions (A then B, B then A) inside a run; a stacked comparison across builds needs the same treatment.
- **Regime.** A part-of-pipeline speedup that is frame-neutral GPU-bound can matter CPU-bound, and the other way round.

## 4. Clock, heat, power, energy

- A governor reacts to load: a change that does less GPU work can lower the clock and show **no** frame-time gain while saving energy; a change that adds work can raise the clock and look cheaper than it is. Look at **cycles per frame** (clock × busy time) as well as milliseconds: cycles are what the change did, milliseconds are what the governor did with it.
- Report with every verdict: GPU clock, the share of time power-limited, die temperature, and energy per frame where you can read it. One fanless machine fell from about 1,400 to 1,110 to 1,250 MHz over a session (one machine's log). A faster arm that ran cooler is not faster.
- Heat is a confound to log, not a finding. Start runs from a settled machine (temperature, load, free memory) and say when one did not.
- **Energy:** when frame time does not move, energy and cycles per frame still show whether the change did less work. State the sampling method and the baseline power.

## 5. Busy against span, and where the time goes

- **Busy against span.** A frame's first-start-to-last-end GPU span includes idle gaps. Busy time comes from stage intervals in a trace, or from a counter heap. A log line that says "GPU time" is usually a span.
- **Stage intervals over spans.** Vertex, fragment and compute intervals from a Metal System Trace. Mesh and task work can carry no label of its own; attribute it to its encoder or it goes missing from your stage table. Check for double counts (one encoder, two interval ids).
- **Measure the mechanism, not only frame time.** Stall time on the threads that matter, page-ins, restores and lock waits say *why* more reliably than slow-frame counts.
- **Traces inflate CPU waits.** In one set of traces on one machine a plain trace slowed some frames to 32 to 38 fps and the counters instrument to 14 fps. GPU-side intervals stay usable; frame time and CPU waits do not.
- **Paging.** Some slowdowns were memory pressure, not GPU. Gate runs on free memory and paging, and count real resident memory, not a footprint that counts compressed memory at full size.
- **Cold caches.** A warm shader cache hides compile cost; test pipeline-compile work from a cold one.

## 6. Exactness: proving a change is the same picture

- **Pixel diff over recorded scenes**, not one frame. Compare each variant with the reference *and* an A/A pair of the reference with itself: a scene that is not repeatable frame to frame (animation, random seeds, time of day) shows differences that are not yours. The A/A pair is the floor.
- **Check every reference for constant output.** A bench whose reference renders a constant frame (for example texture reads through an argument buffer returning zero, giving a black image) gives meaningless timing and trivial exactness: every variant matches a blank reference. Check that each reference scene is not constant before reading any number from it, and recompute verdicts without constant scenes if you find one. Guard the comparison itself too: a diff of two blank images is always zero.
- **Run each bench reference under API and shader validation first.** An unbound buffer, or an out-of-range pool read (an off-by-one in a texture-pool allocation made pool textures read zero in some scenes of one bench), can make a reference near-constant, and then every comparison against it is meaningless. Validation catches these before any number is read; a constant-output check catches the result.
- **Exact by construction versus exact by test.** A rewrite that keeps every operation in the same order is exact by construction; one that reorders float arithmetic is not, even when a test finds no difference. Label which one you have.
- **A list of what the rewrite assumes** (a denormal flush, a NaN rule, no aliased memory, a packed layout), each checked on the hardware and math mode you ship on. A different math mode can change a rewrite that was exact in the first.
- **Inexact can be acceptable if it is named:** state the visible difference class (rounding in the last bit, a few pixels at an edge) and let the owner of the picture decide.

## 7. Per-scene heterogeneity

- Heavy, light and transitional scenes respond differently; a rewrite that wins on fill-heavy scenes may lose on geometry-heavy ones. Report per scene.
- Small scenes are the noisiest: look at the A/A spread per scene, not one pooled number.
- Weight by what matters: a change that helps rarely seen scenes a lot and the common ones not at all is a different result from the reverse. Report a median over scenes *and* a weighted figure (by draws, by time on screen).

## 8. Housekeeping

- **Kill lines before the run.** State for every bench and spec the number that ends it.
- **Synthetic content flatters boundaries.** On cleared tiles a pass boundary was nearly free in our benches, so a boundary cost measured on synthetic passes may not carry to real content.
- **Queue and gates.** Start runs from a settled machine, one at a time. A harness failure is a failure, not a result.
- **Withdrawing figures.** When a figure turns out wrong, say so where it was published and recompute it rather than overwriting quietly.
