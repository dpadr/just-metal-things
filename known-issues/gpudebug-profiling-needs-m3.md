# Command-line GPU debugger profiling needs M3 or later

**Kind:** tool limit  **Status:** reported; not verified here

> **Filed as:** not yet filed. **File this:** copy the template in [REPORTING.md](REPORTING.md), attach the smallest repro, and record the Feedback number here.

## Symptom

The command-line GPU trace tooling's profiling features are reported to require an M3-class or later GPU; on M1 and M2 the trace opens but shader profiling is unavailable.

## Seen on

Reported to us; not exercised on M3.

## Smallest repro

Open a trace on an M2 and ask for shader profiling.

## Workaround

Use Instruments on M1 and M2 hardware.

## Me too

If you see this too, **file your own report** referencing the number above (with your machine, OS and a log), then add your number to this list. A comment on someone else's report does not count the same way. Reports so far: none.

## Feedback

Not filed from here. See [REPORTING.md](REPORTING.md); record the number in "Filed as" above.
