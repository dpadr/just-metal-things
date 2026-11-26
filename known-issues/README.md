# Known issues

One page per issue: the symptom, the OS and hardware it was seen on, the smallest repro (or a note that it is not reduced), the workaround and the status. Pages are version-stamped; an issue seen on one OS version may be fixed on another, so re-test before relying on a page. **Not filed from here:** Feedback numbers are recorded on a page when someone files.

Every page has a **Filed as** field and a **Me too** list.

Statuses: *candidate* (suspected Apple bug, repro not reduced), *suspected* (inferred, not proven), *explained* (cause understood), *as observed* (a tool limit we hit), *reported* (told to us, not verified here).

| Page | Kind | Status |
|---|---|---|
| [GPU frame capture hangs inside the captured frame with two queues](capture-hangs-with-two-queues.md) | suspected OS or tool bug | candidate; may share a cause with the cross-queue render wait stall |
| [Compiler crash on mesh and task shaders with trunc dropped before a truncating conversion](compiler-crash-trunc-dropped-mesh-task.md) | suspected compiler bug | candidate; reduce to a synthetic shader first |
| [Compiler service dies building a mesh pipeline whose fragment input the mesh stage does not declare](compiler-service-dies-on-unmatched-mesh-fragment-inputs.md) | suspected compiler bug | candidate; needs a reduced repro |
| [A render command buffer on a second queue that waits on the first queue stalls for about four seconds](cross-queue-render-wait-stall.md) | suspected OS bug | candidate; needs a reduced repro |
| [Game Mode holds the GPU at its lowest clock after a few minutes](game-mode-clock-collapse.md) | suspected OS behaviour | candidate; M2 and macOS 27 recheck inconclusive so far |
| [Command-line GPU debugger profiling needs M3 or later](gpudebug-profiling-needs-m3.md) | tool limit | reported; not verified here |
| [Page-ins of a mapped file stall, and can deadlock, under the system's periodic disk sync](mapped-file-page-in-stall-under-periodic-sync.md) | OS behaviour | reported; the cause below comes from reading a kernel debug kit and has not been independently verified |
| [The Metal performance HUD log: what we know](metal-hud-log.md) | tool note | unverified |
| [Residency set attached to the queue: a driver state that re-wires memory (name the set per command buffer instead)](residency-set-on-queue.md) | suspected OS or driver behaviour with a workaround | workaround in use; cause open |
| [Empty shader-profiler samples when recording with xctrace attach](shader-profiler-empty-samples-xctrace-attach.md) | tool limit (suspected) | suspected; inferred, not proven |
| [Traces inflate CPU waits and slow the app](traces-inflate-cpu-waits.md) | tool limit | as observed |
| [Xcode cannot profile mesh pipelines](xcode-no-profiling-of-mesh-pipelines.md) | tool limit | as observed; not reported |

Reporting to Apple, and making several people's reports of one bug count: [REPORTING.md](REPORTING.md). A new page starts from [templates/known-issue.md](../templates/known-issue.md).
