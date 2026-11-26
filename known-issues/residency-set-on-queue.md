# Residency set attached to the queue: a driver state that re-wires memory (name the set per command buffer instead)

**Kind:** suspected OS or driver behaviour with a workaround  **Status:** workaround in use; cause open

> **Filed as:** not yet filed. **File this:** copy the template in [REPORTING.md](REPORTING.md), attach the smallest repro, and record the Feedback number here.

## Symptom

With the main residency set **attached to the command queues**, about half of launches fell into a driver state that re-wired memory tens of thousands of times a second. Kernel time went to the GPU scheduler's free-to-wire path and to slow memory-prepare paths, under shared-event signals and commits. Frame rate fell to roughly half or a third, with multi-hundred-millisecond stalls and an idle GPU.

## Seen on

Two Apple-silicon Macs, macOS 27; Xcode version not recorded. Other projects attaching sets to queues have reported similar kernel functions.

## Smallest repro

Not reduced. The evidence is a comparison of launches: about two dozen launches tested on the two machines, with the set attached to the queue (about half fell into the state) against the set named on each command buffer (the state did not appear in any launch; Fisher exact tests gave p below 0.05 on each machine). A reduction: a Metal 4 app with one residency set holding a few hundred allocations, attached to the queue, signalling shared events every command buffer; launch it repeatedly and watch kernel time and frame rate.

## Workaround

Name the residency set on **each command buffer** (`useResidencySet` before ending it) instead of attaching it to the queue. Cost: about 0.7 to 1 microsecond per naming (derived from one application's log counters). Apple documents queue-attached sets as applying to every command buffer, so why the two forms behave differently is **unknown**: this is a route around the state, not an explanation. Apple's guidance says both forms are valid and queue-level attachment is the simplest, with a limit of 32 sets per queue and per command buffer (shared across a suspend/resume chain). In one renderer the two-queue mode requires the per-command-buffer form.

## Notes

- Related, not the same: a rare **hang inside a residency-set commit** (the process unkillable until reboot) was seen both before and after the change; cause unknown.
- Resources in a residency set are wired (macOS cannot compress or page them): keep pools the GPU does not need out of the set.

## Me too

If you see this too, **file your own report** referencing the number above (with your machine, OS and a log), then add your number to this list. Reports so far: none.

## Feedback

Not filed from here. See [REPORTING.md](REPORTING.md).
