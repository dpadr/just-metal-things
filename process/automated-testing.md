# Automated testing: head or no head, and what else spoils a run

Automating measurements removes the human who would notice a banner over the window, a backup starting or a laptop going to sleep. Each of these has spoiled real runs. This page lists them, how to detect each, and a checklist a runner can enforce. Statements marked **(unverified)** are from general knowledge and were not exercised by us.

## 1. Headless by default

Run **without a window** unless the test is about presentation. A headless run has no compositor, no display link and no drawable waits, so it measures the GPU and CPU work alone, repeatably, and cannot be spoiled by what is on the screen.

A **head** (a visible, usually fullscreen window) is needed when the test is about:
- pacing, present and drawable latency, the display link;
- frame generation and upscaler output (they present);
- direct against composited presentation;
- a play-readiness check or a picture check that needs the real display path.

What a head costs: the run can be spoiled by anything that appears over the window, sleeps the display or changes the display mode; it needs a person's machine to be left alone; fullscreen transitions take time and can fail; and the numbers are **not comparable** with headless ones (never mix them in one comparison). Record which kind each run was: a request for fullscreen alone may still produce a headless run, so read what the run recorded.

## 2. Headed confounds

| Confound | What happens | Detect | Prevent |
|---|---|---|---|
| **Notification or popup over a fullscreen app** | the system composites instead of presenting directly: pacing and latency change for the whole run | record whether the window was occluded and whether presentation was direct (the performance HUD or the layer's presentation mode); flag any run with a window of another application over the game | Focus / Do Not Disturb on, other apps closed, and a pre-run check that waits (with a cap) while a raised-layer window is on screen, and retries the job a few times before holding it |
| **Screen sleep and display dimming** | frames stop, the session may lock, a run stalls or ends | log display-sleep and lock events; doctor check | `caffeinate -dims -w <runner pid>` tied to the runner so it lasts as long as the runner (redone after each runner restart); no screen saver |
| **A locked screen** | a fullscreen job cannot create its window | check before start | let jobs that need a head wait, and let the next job that can run go first |
| **Fullscreen Space transitions** | the transition animation and the first seconds after it are not steady state | skipping the first seconds, and logging the transition | waiting for the window to settle before the first measured phase |
| **Display refresh against the target rate** | a 120 Hz display made a 30 fps cap pace worse than 60 Hz in one test | record the display mode with each run | measure at the mode you ship; a 60 Hz mode suited a 30 fps cap best |
| **Game Mode** | the GPU clock can collapse after a few minutes of fullscreen play ([known issue](../known-issues/game-mode-clock-collapse.md)) | log GPU clock per phase | turning it off for the app (`LSSupportsGameMode` false) |
| **Back-to-back fullscreen launches** | eight fullscreen launches in about three minutes on one OS preceded a WindowServer watchdog panic (seen once) | n/a | spacing fullscreen launches apart, one launch per job, no loops of launches |

## 3. Background daemons

macOS runs maintenance work that can take whole cores for minutes (one real case below) and is invisible to a script that only watches the measured program: Spotlight indexing (`mds`, `mdworker`), the system's duet/predictive daemons (`duetexpertd` and similar), shortcut and automation helpers (`BackgroundShortcutRunner`), photo and media analysis (`photoanalysisd`, `mediaanalysisd`), Time Machine backups, iCloud and file-provider sync, and software updates. A real case (one run): a phase was lost to 100 to 229 % CPU from a desk script plus daemons.

**Detecting them during a run:**
- Sample the CPU of **other** processes every few seconds for the whole run, and attribute it per phase: [`tools/ab/loadguard.py`](../tools/ab/loadguard.py) samples with `top` and checks each block against a threshold and duration.
- **Invalidate** a phase in which others stayed above a threshold (for example 100 % of a core for 30 seconds): in an in-run A/B drop only the pairs that phase touched; in a run-versus-run block the whole run is invalid.
- Log the top offenders by name, so a recurring daemon can be dealt with.

**Reducing them (ahead of the run window; changing the system's settings is the machine owner's decision):**
- Exclude work folders from Spotlight (the Spotlight privacy list, or a `.metadata_never_index` file in the folder **(unverified on the current OS)**); keep big trace and build folders out of indexes and sync.
- Pause or exclude backup folders (`tmutil addexclusion` **(unverified)**) and iCloud sync for work folders; do not import into the photo library during runs.
- Run on AC power; battery changes the thermal and QoS behaviour of many daemons.
- Use a **fixed run window** (for example at night), with maintenance scheduled outside it and software updates deferred.
- No desk scripts, builds, trace exports or big copies during a run ([queue-discipline](queue-discipline.md)).

## 4. Other automation confounds

- **The runner's own priority.** A runner started from a niced or background-QoS shell passes that priority to every job and every measured program: overnight runs showed a visibly lower GPU clock until this was found. The runner should refuse to start at nice > 0, the doctor should check it, and the measured program's priority needs checking too.
- **Local Network permission.** A runner started from another application's process tree can lose OS network permission when that tree ends, so jobs that reach other machines fail with an unexplained "undefined error". Start the runner from a terminal session or a launch agent that outlives your other tools.
- **Scripted input timing.** Time replayed key presses against the application's own clock or state, not wall time; a slow run lands later in the route. Use a deterministic time source where available, and say when you did. A fixed route that repeats with the phase period locks an arm to a scene ([scenelock.py](../tools/ab/scenelock.py)).
- **Save-state determinism.** A scene reached from a save file needs to start from the same state each time: copy the save rather than reuse a mutated one, and fix random seeds and time of day; otherwise two runs are different scenes.
- **Thermal and power gates.** Wait for a cool machine before each run; log the thermal level, clock and power-limited share with it; require AC.
- **Paging and free memory.** A gate on free memory and paging before each run, and a log of swap-ins during it: a run that paged is a memory result, not a GPU result.
- **Disk floors.** Under the floor, run jobs wait; apps may change behaviour at low space ([disk-space.md](disk-space.md)).
- **Leftover processes and locks.** Check that no other copy of the measured program is running before a job, and that a previous job's lock is not stale.

## 5. A checklist a runner can enforce

**Before the job starts (refuse and requeue or hold, with the reason):**
- [ ] runner at nice 0; machine on AC; keep-awake tied to the runner; no screen saver
- [ ] no hold set; no other measured program running; lock free
- [ ] temperature and thermal pressure below the gate; free memory above the floor; no paging
- [ ] free disk above the floor
- [ ] display awake and unlocked, for a headed job; no other app's window over the screen; Focus on; display mode as required
- [ ] background load low for the last minute (loadguard sample over the previous minute)
- [ ] required input files exist (`--needs`); the app and its manifest are the ones named

**During each phase:**
- [ ] sample other processes' CPU, GPU clock, power state and temperature
- [ ] record whether the window was occluded and presentation direct (headed)
- [ ] note paging; stop the job if a guard (memory, disk) trips, and move its run folder aside

**After the job:**
- [ ] check each phase against the thresholds; mark spoiled phases invalid with the reason
- [ ] release keep-awake and holds the job set; write the verdict note (state and next step) before anything else
- [ ] a failed or refused job is never a data point

Related: [queue-discipline.md](queue-discipline.md), [records.md](records.md), [method/measuring.md](../method/measuring.md).
