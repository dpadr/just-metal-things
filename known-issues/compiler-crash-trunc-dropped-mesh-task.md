# Compiler crash on mesh and task shaders with trunc dropped before a truncating conversion

**Kind:** suspected compiler bug  **Status:** candidate; reduce to a synthetic shader first

> **Filed as:** not yet filed. **File this:** copy the template in [REPORTING.md](REPORTING.md), attach the smallest repro, and record the Feedback number here.

## Symptom

The Metal shader compiler crashes on mesh and task shaders in which the `trunc` before a truncating integer conversion has been removed (`int(x)` instead of `int(trunc(x))`). The same rewrite is applied in vertex and fragment shaders without trouble (implied by use, not tested separately).

## Seen on

macOS 27 on an M2-class Mac; Xcode version not recorded.

## Smallest repro

Not reduced. Suggested reduction, not tried: take a small mesh function containing `int(trunc(x))`, rewrite it to `int(x)` and build it as a mesh pipeline.

## Workaround

Keep the rewrite off mesh and task stages (see [trunc-before-int-conversion](../cards/trunc-before-int-conversion.md)).

## Me too

If you see this too, **file your own report** referencing the number above (with your machine, OS and a log), then add your number to this list. A comment on someone else's report does not count the same way. Reports so far: none.

## Feedback

Not filed from here. See [REPORTING.md](REPORTING.md); record the number in "Filed as" above.
