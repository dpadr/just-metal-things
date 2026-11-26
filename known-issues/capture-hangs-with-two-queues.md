# GPU frame capture hangs inside the captured frame with two queues

**Kind:** suspected OS or tool bug  **Status:** candidate; may share a cause with the cross-queue render wait stall

> **Filed as:** not yet filed. **File this:** copy the template in [REPORTING.md](REPORTING.md), attach the smallest repro, and record the Feedback number here.

## Symptom

Capturing a frame with the Xcode debugger or `MTLCaptureManager` hung inside the captured frame (queue fences never completed, 12 to 19 s) in a two-queue app, two of two tries. A single-queue run completed.

## Seen on

macOS 27 on an M2-class Mac; Xcode version not recorded.

## Smallest repro

Not reduced. A two-queue app (see [cross-queue render wait stall](cross-queue-render-wait-stall.md)) with a capture started around a frame in which the second queue waits on the first.

## Workaround

Capture with one queue (a switch that disables the second queue), and measure two-queue effects with traces, not captures.

## Me too

If you see this too, **file your own report** referencing the number above (with your machine, OS and a log), then add your number to this list. A comment on someone else's report does not count the same way. Reports so far: none.

## Feedback

Not filed from here. See [REPORTING.md](REPORTING.md); record the number in "Filed as" above.
