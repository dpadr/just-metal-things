# A render command buffer on a second queue that waits on the first queue stalls for about four seconds

**Kind:** suspected OS bug  **Status:** candidate; needs a reduced repro

> **Filed as:** not yet filed. **File this:** copy the template in [REPORTING.md](REPORTING.md), attach the smallest repro, and record the Feedback number here.

## Symptom

A render command buffer committed to a second `MTL4CommandQueue` that holds a queue-level wait on the first queue's in-flight work intermittently stalls for about 4.0 s. Work committed to the first queue with no cross-queue wait also stops completing for about 4 s, and the cross-queue wait is then broken: the head starts before the work it waited for has finished, so the ordering is lost too.

## Seen on

macOS 27 on an M2-class Mac; Xcode version not recorded. Rate: roughly one in 200 to 1,500 routed render command buffers; several stalls in a run.

## Smallest repro

Not reproduced in a standalone program: about 72 synthetic scenarios (clear-only and with real draws, both wait directions) and 240 rounds with real pipelines never stalled; compute command buffers waiting across queues have never stalled. In the app, a decisive pair on one build: a GPU wait in the command buffer gave stalls and broken waits; a CPU gate in its place gave none in about 1,600 command buffers. A reduction: two queues, a render command buffer with a queue wait on in-flight first-queue render work, run until a stall.

## Workaround

Keep render work on one queue; route only compute to a second queue. Host timeouts and paging were ruled out as the cause.

## Me too

If you see this too, **file your own report** referencing the number above (with your machine, OS and a log), then add your number to this list. A comment on someone else's report does not count the same way. Reports so far: none.

## Feedback

Not filed from here. See [REPORTING.md](REPORTING.md); record the number in "Filed as" above.
