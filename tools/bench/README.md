# Offline shader benches

An offline shader bench times one shader (or a base against variants) on synthetic or recorded draws, away from the application. It is fast, repeatable and isolates the shader, which is why it is the usual first test for a shader rewrite ([cards](../../cards/README.md)). It is also easy to get wrong: a bench can report a speedup that is not there, or "exact" for a rewrite that is broken.

[shaderbench.swift](shaderbench.swift) is the **minimal** version (a sketch: built and run once on a tiny synthetic pair, see its header). [boundarybench.swift](boundarybench.swift) prices pass boundaries on synthetic content. [pixdiff.py](pixdiff.py) is a pixel comparison with the constant-reference guard for images you write out yourself; `shaderbench` does its own in-process compare. This page lists what a **real** bench adds, as shapes, from experience with one.

## 1. Replay: what a scene is

- **One draw per scene, full screen.** A recorded draw (its shader, state and render-target size) becomes a scene, and the fragment shader runs over a full-screen triangle at the pass's size, not over the draw's own geometry or overdraw. So the time is the shader's per-pixel cost, not its share of the frame: **weight by frame share or draw count afterwards.**
- **Inputs:**
  - Uniform data from the recorded bytes where you have them; where not, a stated fill (words of 1.0, or zeros).
  - Varyings synthesized as linear ramps across the screen.
  - Textures with random data in their declared type and format; samplers with the recorded filter, wrap and LOD state.
  - Storage buffers filled by role.
  - Render targets in the shader's output formats.
- **Every binding the shader declares needs a fill.** An unset one is an undefined read that changes with any recompile. That includes side tables (a buffer-size table, for example).
- **Make random float data finite.** Random bits in float and depth formats (packed small-float formats included) produce Inf and NaN; under fast math the output then depends on instruction scheduling, not on your change.
- **Pipeline form:** building the pipeline the way the product builds it mattered. Whole pipelines and pipelines specialized from an unspecialized base differed materially on register-heavy shaders (a bench-derived figure of up to about 20 %, not independently re-checked), and compiler statistics exist only for the whole form: do not assume the register counts you read apply to the form you time.
- **Function constants** set as the product sets them.
- **Same resources for every variant:** one argument buffer per run, shared by all variants, built from the first library's reflection, with the same resource objects for every arm.
- **Indirect dispatches:** the group count is written on the GPU, so the bench needs a stated size, and occupancy results at a small guessed size may not transfer.
- **Synthetic inputs can mislead:** they can drive data-dependent loops unbounded (a GPU hang) or skip the real branches. Prefer recorded data and say when inputs are synthetic.

## 2. Timing

- **Clock:** GPU timestamps of the command buffer (end minus start), one pass per measurement.
- **Repeats:** a few unmeasured warm-up passes, then 20 to 40 measured ones. Report the median and the interquartile range.
- **Net time:** run an empty-shader pass in the same run as the floor and report results net of it. A shader within a few percent of the floor is untimeable: exclude it rather than report it.
- **Both orders:** run the arms in one order, then reversed, as two separate runs. A verdict needs both orders to agree in direction.
- **A/A:** include a byte-identical copy of the reference library as an extra arm. Its deviation is the noise band, reported beside every verdict. Small scenes can swing by tens of percent.
- **Clock state is not controlled, but it shows.** A whole run can shift (one doubled between orders), so we compared **within** a run, not across runs.

## 3. The constant-reference guard

After the first order, read the reference arm's float output. If every pixel holds one identical value (exact equality), the scene is degenerate: we fail it, record "constant reference", and do not time it. Cases seen:

- everything discarded, output all zeros;
- every texture read returning 0, giving a constant opaque black;
- an integer constant.

In some scene sets this removed 10 to 15 % of the scenes. See [method/measuring.md](../../method/measuring.md#6-exactness-proving-a-change-is-the-same-picture).

## 4. Pixel compare

- **Readback:** every arm renders to 32-bit float RGBA targets, compared against the first arm.
- **Report:** pixels differing (count and percent), pixels beyond a small relative tolerance (1/512 was used), maximum relative difference, mean absolute difference, and NaN mismatches.
- **"Exact" means zero differing pixels.**
- **Compiler drift:** accept a difference as compiler drift only if rebuilding **both** arms with FMA contraction and fast math off gives zero differing pixels. Magnitude alone does not settle it.
- **Per scene:** one row per scene, with both orders' net-time deltas and the diff. Aggregate as the median **and** a draw-weighted mean, with the A/A over the same scenes.

## 5. Traps that bit us

- **Reference and product binding paths differ.** Texture reads through an argument buffer returned zero in a few scenes when the buffer was filled through the API's argument encoder, while the product writes resource handles itself. The reference rendered black, and any variant that read the textures differently looked "not exact". Compare the bench's fill with the product's.
- **NaN and Inf fills** (above).
- **Unfilled side tables** (above).
- **Scripts that grep tool output can hide an error:** a timing row went missing silently. Fail loudly when an expected row is absent.

## What the sketches showed when run

On a tiny synthetic case (640x360, a few draws), once each, so shapes, not evidence about any application:

- **shaderbench:** an A/A (a byte copy) gave 0 differing pixels and a paired median difference of 0.00 ms, with individual pairs scattering by a few tenths of a millisecond (medians are what to read); a variant with three times the loop trips came out +130 % with different pixels (exit 1); a variant rendering a constant colour tripped the guard (exit 2).
- **boundarybench:** with opaque draws the merged pass looked about five times faster than split, around 70 microseconds per extra boundary, because hidden-surface removal let the merged pass skip shading the split passes had to do. With additive blending (no draw can be hidden) the difference fell to about 15 % and about 13 microseconds per boundary. The first number would have been published as a boundary cost; it was mostly shading.
- **xctrace_export.py:** on one existing 100 MB trace it listed 119 tables, exported device and encoder tables, and reported an empty table (display compositor events in a headless run) as empty instead of silently writing nothing.

## What the sketch does not have yet

Recorded-draw replay, per-binding fills (including finite fills for float and depth formats and unfilled side tables), argument-buffer handling, whole-versus-specialized pipeline builds, a function-constant setup, net-of-floor timing and IQR, separate-run order reversal, FMA-off rebuilds for drift, a relative-tolerance compare with NaN accounting, per-scene reporting and weighting, indirect-dispatch sizes, and fail-loud handling of missing rows. It covers the guard, alternating order, an A/A by passing the same file twice, a pixel compare, and additive blending so layers cannot be hidden. Contributions that grow it toward the list above are welcome.
