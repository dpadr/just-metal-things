# Xcode cannot profile mesh pipelines

**Kind:** tool limit  **Status:** as observed; not reported

> **Filed as:** not yet filed. **File this:** copy the template in [REPORTING.md](REPORTING.md), attach the smallest repro, and record the Feedback number here.

## Symptom

The Xcode GPU debugger could not profile mesh pipelines in our tests, and its captures of a heavy frame were 6 to 8 GB, so writing one could outlast a run guard.

## Seen on

macOS 27 on an M2-class Mac; Xcode version not recorded.

## Smallest repro

Capture a frame that draws with a mesh pipeline and open the per-pipeline profiling.

## Workaround

Get per-pass limits from Instruments' GPU counters instead, and attribute unlabelled mesh intervals to their encoder (see [method](../method/measuring.md)).

## Me too

If you see this too, **file your own report** referencing the number above (with your machine, OS and a log), then add your number to this list. A comment on someone else's report does not count the same way. Reports so far: none.

## Feedback

Not filed from here. See [REPORTING.md](REPORTING.md); record the number in "Filed as" above.
