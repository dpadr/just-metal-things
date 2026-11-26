# Empty shader-profiler samples when recording with xctrace attach

**Kind:** tool limit (suspected)  **Status:** suspected; inferred, not proven

> **Filed as:** not yet filed. **File this:** copy the template in [REPORTING.md](REPORTING.md), attach the smallest repro, and record the Feedback number here.

## Symptom

A Metal System Trace recorded from a custom template with the shader profiler enabled, started by `xctrace record --attach`, has an empty shader-profiler sample table, while a recording made in the Instruments app had samples.

## Seen on

macOS 27 on an M2-class Mac; Xcode version not recorded.

## Smallest repro

Record the same template twice, once by `xctrace record --attach` and once in the Instruments app, export the shader-profiler table of each and compare row counts.

## Workaround

Record in the Instruments app when you need per-line shader samples; use the attach path for stage intervals, which it records correctly.

## Notes

Not proven: a GUI recording was requested to confirm.

## Me too

If you see this too, **file your own report** referencing the number above (with your machine, OS and a log), then add your number to this list. A comment on someone else's report does not count the same way. Reports so far: none.

## Feedback

Not filed from here. See [REPORTING.md](REPORTING.md); record the number in "Filed as" above.
