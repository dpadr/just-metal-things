# Disk space

A full disk quietly wrecks measurements: apps change behaviour when space is low, guards abort runs, and caches thrash. Treat free space as a resource with a floor.

- **Floors.** Set a run floor (no run or A/B job starts under N GB free) and a stricter warning floor. Builds and small jobs go first when runs wait on the floor. A doctor check fails while run jobs wait on it.
- **Apps may change behaviour at low space.** An app that backs its memory with a file can fall back to anonymous memory below a threshold, changing paging and frame times. Record free space with every run, and fail a run-versus-run comparison whose arms differ in it.
- **Clones, not copies.** On APFS, cloning large app bundles, archives and shader libraries (`cp -c`) costs no space until a file changes, so a build tree can be duplicated for a variant at almost no cost. A clone's savings can shrink when the original is deleted, so delete with the census below, not by guess.
- **Census before delete.** Before deleting anything, list it with size, age, owner and whether anything references it (a queued job, a manifest, a running build). Delete only what you made, after its results are recorded, and ask before deleting anything others played or measured with. A short list of candidates ordered by size and safety helped.
- **Guards that abort cleanly.** A run guard (free space, memory) stops the job with a clear reason and leave things so that a requeue starts clean: a refused run's folder is moved aside instead of leaving a half-run in the results. A refusal before launch is not a failure of the experiment.
- **Big scratch data lives on the big volume,** not the home folder; one shared tool environment for every project avoids a Python venv per task.
- **Large traces are temporary.** Export what you need, delete the raw trace when it is safe, and keep the exported tables. Trace temp files in system temp folders also needed cleaning.
- **No big disk I/O during a measured run.** See [queue-discipline.md](queue-discipline.md).
