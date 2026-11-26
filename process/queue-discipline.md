# Work queue discipline

Measurements are only as good as the machine they run on. A queue makes "the machine was idle and settled" true by construction. This is what we run; each item comes from a failure.

## How it runs

1. **One GPU run at a time.** Two runs on one GPU, or a build beside a run, contaminated each other. A single runner takes jobs in order and holds one lock for the whole job.
2. **Lanes.**
   - **Run lane:** anything that drives the GPU or must have the machine quiet (A/B runs, traces, benches, soak tests). Holds the lock.
   - **Build lane:** compiles, shader builds, packing. Runs only while no run holds the lock, and nothing runs during it.
   - **Quick lane:** a smoke run, a test suite, a compile probe or a one- to two-minute check, with a hard time cap (kill the process tree, fail the job, requeue as a normal job). Starts ahead of other jobs but never interrupts the running one.
   - **Remote lane:** a build on another machine (push, build, pull the artifact back) beside the run lane, one at a time, with its own cap. In ours it never starts the program the run lane measures.
3. **Gates before a run starts:** settled temperature, load, free memory, no paging, free disk above the floor, on AC power, no other process of the measured program running, no other application's window over a fullscreen run. A refused run goes back to the head of the queue or to a held state with the reason, not into the results.
4. **A queue failure is not a result.** If the harness broke, rerun the job; do not report a number.
5. **Holds.** A person can pause the queue (for example to use the machine for other work): the running job finishes, nothing new starts. A hold set by a person is lifted only by that person; another worker's hold does not replace it. Log every hold and release with who and when.
6. **Then-wait chains.** A job that decides the next test (an A/B verdict that sets the next experiment) is marked "then wait": when it ends, the queue stops and starts nothing more until someone reads the result, queues what comes next and releases the wait. Without it the queue runs the next job on a stale decision.
7. **Job snapshots.** A queued job runs the harness as it was at submit time; after editing a script, requeue the job. (Jobs that ran an edited script's old copy silently lost files.)
8. **No heavy work on the machine while a run holds the lock** (builds, test suites, large git operations, trace exports, big disk copies). It goes in the build lane, or on the other machine.
9. **Stop a job through the queue,** not by killing its script: killing the script can orphan the measured program, which may then run outside the lock.
10. **Do not kill a running measured program from outside** to "free" the queue unless it is provably hung: a signal mid-run once left a program stuck exiting and wedged the queue until reboot.

## Failures that shaped it

- **A job that needs another job's output waits on that output explicitly** (a file the first job writes last), not on queue order. A run script's first line checks that its inputs exist and stops with a clear message if not.
- **Wait on the output file, not on status text.** A helper that waits for a job to leave the queue by searching the queue's status text can match the job's own "done" line and wait forever. Test the wait condition against a finished job.
- **Syntax-check or compile-check a change on the build machine before queueing its build:** a queued build that fails on a typo costs a full queue turn.
- **Record the task's state and next step right after every job end.** A hook that refuses to end the turn otherwise kept verdicts from being lost.

## Health checks

- A **doctor** command that prints PASS or FAIL per invariant: one runner alive and at normal priority; the lock and the running job agree with live processes; no stale restart flag; no stuck-exiting measured program; helper services alive; the machine will not sleep during a run (a keep-awake assertion on the runner), no screen saver; holds and user steps with their age; jobs a gate keeps refusing; gate readings that do not parse.
- **A new queue failure is not fixed until the doctor checks for it.** Fix the tool, then add the check; a manual step or a note does not hold.
- An **idle check** on each machine every few minutes: is the GPU idle with work waiting? Is a job stuck (no log progress)? Nudge the owner.
- **Restart path:** one command that clears stale flags and restarts everything in order, harmless to run twice, never stopping a live runner.

## Conditions to log with every run

Clock, share of time power-limited, die temperature, free memory, paging, free disk, power source, thermal pressure level, whether a window was occluded, whether the run was headed or headless. See [method/measuring.md](../method/measuring.md).

## Headless by default

Run without a window unless the test is about presentation (pacing, drawable latency, the display link, frame generation, upscaler output, a play-readiness check, a picture check that needs the real display path). Headed and headless numbers are not compared with each other. A fullscreen request alone may still produce a headless run: check what the run recorded.

## Machines that heat

A fanless machine drops its clock when hot. A thermal gate (wait until cool) before each run, and a log of clock and temperature with each, turn "the run was slow" into a measured confound.
