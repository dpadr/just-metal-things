# Traces inflate CPU waits and slow the app

**Kind:** tool limit  **Status:** as observed

> **Filed as:** not yet filed. **File this:** copy the template in [REPORTING.md](REPORTING.md), attach the smallest repro, and record the Feedback number here.

## Symptom

Recording a Metal System Trace makes the CPU commit late, so frame-start gaps and CPU waits under a trace are not the app's. In our runs a plain trace slowed frames to 32 to 38 fps and the counters instrument to 14 fps; at the same settings and scene, frames were about a quarter to a third longer under a plain trace than with no tool attached.

## Seen on

macOS 27, M2-class Mac.

## Smallest repro

Time the same route with and without the trace attached.

## Workaround

Read GPU-side intervals from traces; read frame time and CPU waits from runs with no tool attached (the app's own counters or commit feedback).

## Me too

If you see this too, **file your own report** referencing the number above (with your machine, OS and a log), then add your number to this list. A comment on someone else's report does not count the same way. Reports so far: none.

## Feedback

Not filed from here. See [REPORTING.md](REPORTING.md); record the number in "Filed as" above.
