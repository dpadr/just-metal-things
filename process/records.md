# Records: builds, tasks, kill lines, A/A

Practices that keep a long project honest.

## Log every build

One dated entry per build: the commit (and whether the tree was dirty), the toolchain or shader-library version, what changed, the switches that were set, the jobs it ran in and what was observed. Without it, "which build was that run?" cannot be answered a week later. When you swap a component into an existing build, its shader-library version has to match the app's: the build log shows it.

## Task rows

One line each: an ID **with a label** ("ID-12" is meaningless alone; "ID-12 (encode-ahead)" is not), the question in one sentence, owner, state, next step, link to the spec or note. A row keeps its ID from backlog through scheduled to closed (IDs are not reused). Findings are written once, in one place, and linked from everywhere else.

## Specs before new designs

New design work gets a short spec first (what is wrong with the measurement, the rule, steps with a kill line each, expected gain and basis, what is open). Porting an existing, reviewed change onto a build does not need one.

## Kill lines

Every bench, spec and step states the number that ends it, before the run. "If the gain is under 0.5 ms, stop." A result under the line is recorded as a data point on the technique's card, not as a failure. Kill lines stop a project from digging a masked candidate.

## A/A habits

- An A/A beside every verdict, and more than one before trusting a small difference.
- The A/A runs through the same harness path as the A/B.
- Report the A/A spread beside the number, per scene.
- A change that moves an A/A is a harness bug.

See [method/measuring.md](../method/measuring.md) for the statistics.

## Withdrawing a result

When a figure is wrong, say so where it was published, recompute it, and record why (a degenerate reference, a confound, a harness bug). A withdrawn figure that stays in a table misleads for weeks.

## Learnings

Keep a plain-language learnings log by area with a depth level (we can measure it; we fixed it in our code; we understand what the application means to do; we shape the work to the hardware). It tells a newcomer where the project stands and which claims are earned.

## Coordination

A coordinator and named workers with task records; a person's approval for anything outward-facing or destructive; messages carrying the task label; large findings in a notes file, not a message; workers hand over with a note and then start fresh on the next task.
