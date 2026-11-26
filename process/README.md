# Process: how the work is run

How a small team (human and agent) runs performance work on one or two Macs without fooling itself. These practices each earned their place through a failure.

| Page | What |
|---|---|
| [queue-discipline.md](queue-discipline.md) | One GPU run at a time, build lane and run lane, holds, then-wait, health checks, gates |
| [disk-space.md](disk-space.md) | Free-space floors, clones instead of copies, census before delete, guards that abort cleanly |
| [automated-testing.md](automated-testing.md) | Headless against headed runs, headed and background-daemon confounds, other automation confounds, a runner checklist |
| [records.md](records.md) | Logging every build, task rows, kill lines, A/A habits, findings written once |

The matching tool is [../tools/queue/](../tools/queue/README.md).
