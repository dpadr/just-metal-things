# Compiler service dies building a mesh pipeline whose fragment input the mesh stage does not declare

**Kind:** suspected compiler bug  **Status:** candidate; needs a reduced repro

> **Filed as:** not yet filed. **File this:** copy the template in [REPORTING.md](REPORTING.md), attach the smallest repro, and record the Feedback number here.

## Symptom

Building a task or mesh render pipeline whose fragment function declares an input the mesh stage does not output (a name or type mismatch) kills the Metal compiler service instead of returning the usual "fragment input(s) mismatching or not written" link error. The app sees an interrupted-connection error after multiple retries; concurrent background pipeline compiles and a pipeline-archive flush die with it, and in a running app this showed as sustained frames of several hundred milliseconds.

## Seen on

macOS 27.2, M2-class Mac. **Contrast:** the same kind of mismatch on a vertex plus fragment render pipeline fails cleanly with a link error.

## Smallest repro

Not reduced. Two real cases were seen (one with a task stage); both had a fragment input such as a three-component input named for a subset of a location that no stage writes. A reduction should try a synthetic mesh writing a four-component output at one location with a fragment reading a three-component input at the same location (a name mismatch), and the same with only a type mismatch, to learn whether any unmatched mesh-to-fragment interface kills the service or only some.

## Workaround

Validate mesh/fragment pairs before compiling: a pixel shader keeps its full inputs unless every partner is known and none is a mesh stage. A pair recorded nowhere would still hit the problem.

## Me too

If you see this too, **file your own report** referencing the number above (with your machine, OS and a log), then add your number to this list. A comment on someone else's report does not count the same way. Reports so far: none.

## Feedback

Not filed from here. See [REPORTING.md](REPORTING.md); record the number in "Filed as" above.
