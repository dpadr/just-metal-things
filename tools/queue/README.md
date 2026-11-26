# jobqueue: a small work queue for measurement machines

A standalone, file-based queue that makes "the machine was idle and settled" true by construction. Standard-library Python 3.8+, one file ([jobqueue.py](jobqueue.py)), tests in [../tests/test_queue.py](../tests/test_queue.py). The practices behind it are on [process/queue-discipline.md](../../process/queue-discipline.md).

## Quick start

```
export JQ_DIR=$PWD/.jq
python3 jobqueue.py submit build me compile --cwd ./project -- make   # options go before the --; the command after it
python3 jobqueue.py submit run me abtest --needs ./app.built --then-wait -- ./run_ab.sh
python3 jobqueue.py runner            # leave running (or `runner --once` from cron)
python3 jobqueue.py status
python3 jobqueue.py hold              # pause: the running job finishes, nothing new starts
python3 jobqueue.py release --user
python3 jobqueue.py doctor            # PASS/FAIL per invariant
```

## What it does

| Feature | How |
|---|---|
| One run at a time | a directory lock (`locks/main/`, with an `owner` file holding the runner's pid and the job); stale locks are detected by a dead pid and cleared |
| Lanes | `run`, `build`, `quick` (hard cap, `quick_max`, kills the process tree, exit 124, goes first), `user` (a step only a person can do: nothing submitted after it starts, quick jobs included, until `done <id>`), `remote` (own lock, `locks/remote/`, own cap, its own runner thread, so it runs beside the main lane) |
| Gates | `queue.conf`: `min_free_gb: N /path` and any number of `gate: <shell command>` (thermal, power, load, memory ...) that needs to exit 0 before a **run** job starts; refusals are logged to `logs/gates.log` |
| Holds | `hold [name]` pauses the main lane (not the remote lane); `user*` holds are lifted only with `release --user`; every hold and release goes to `holds.log` |
| Then-wait | `--then-wait`: when the job ends (pass or fail) the queue creates `wait:<id>` and starts nothing more until `release wait` |
| Inputs | `--needs FILE`: the job waits in `deferred/` until the file exists (better than relying on queue order); paths are made absolute at submit |
| Job end inbox | one line per finished job in `inbox/<owner>.md` |
| Task link | `--task` and `--desc` are recorded in the job file |
| Requeue | `requeue <id>` moves a failed or done job back to pending (or deferred if its inputs are missing); the job file stores the command, not a copy of your scripts, so a script edited after submit runs as edited |
| Doctor | lock not stale; a running job has the lock and a live process; a runner is alive; disk floors; gates pass now; info lines for deferred jobs and holds |

## Job files

```
# owner: me
# tag: abtest
# kind: run
# cwd: /path
# then: wait
# needs: /path/app.built
./run_ab.sh
```

Jobs run with `JQ_LOCKED=1`, `JQ_JOB=<id>`, `JQ_DIR` in the environment: a script should not take the lock itself, since the runner already holds it.

## Not included

A web page, feeders that keep another machine's build lane fed, the specific gates (you supply them as commands), thermal and battery gates beyond what a gate command can check, window checks for fullscreen runs, and any knowledge of what a job is. The remote lane runs the command you give it (for example `ssh other-machine 'build ...'`) under its own lock and cap; it does not copy artifacts for you.

## Lessons that shaped the design (from a longer-lived queue)

- **Stop a job through an abort file the runner polls** (`jobqueue.py abort <id>`; `abort ALL` stops whatever runs and is not cleared automatically), not by killing the job's script or by name: killing the script orphans the measured program, which then runs outside the lock, and a force-killed GPU client can wedge the kernel until a reboot. The runner sends a polite stop first and force-kills only after `kill_grace` seconds (default 60; 0 = never), which is a last resort for that reason.
- **A runner restarted mid-job** used to fail the job and start another beside it. A longer-lived queue **adopts** a running job whose process tree is still alive (keeps the lock, starts nothing, waits, and finishes the job when the tree is gone, exit 125 if no result file exists). This minimal version does not adopt: restart it only when no job runs.
- **Snapshots:** a longer-lived queue runs a job with the tools as they were at submit, so a script edited afterwards needs a requeue; untracked helper files are missing from such a snapshot, so fall back to the live copy. This minimal version stores the command, not the tools.
- **Priority:** a runner started from a niced or background shell passes its nice to every job and measurement. The runner here refuses to start at nice > 0, and the doctor checks the shell.
- **Network permission:** a runner started from another application's process tree can lose OS network permission when that tree ends; start it from a terminal session or launch agent if jobs reach other machines.
- **Sort order:** job ids start with a timestamp so name order is FIFO; a locale that changes collation breaks it (force byte order; Python's string sort already is).
- **Holds layer:** a transient exiting process was once taken for a frozen one and its automatic hold replaced the person's hold. Requiring a state to persist before holding, and keeping a system hold from overwriting a user hold, fixed it.
- **Every idle test checks holds**, including a fallback that builds locally when the other machine is busy; one forgot, and ignored a user hold.
- **A stuck-program hold blocks only jobs that launch the measured program:** decide that from the program's own files and wrappers, outside comments and quoted strings, not from a keyword grep.
- **Renaming a job breaks dependencies on its id:** keep the first id in the file.
- **A stale, owner-less lock froze the lane all night:** locks carry an owner file with a pid, and the doctor fails on a stale one. A remote lane also needs a stale rule for its lock (its job is not in running/ for more than N seconds).
- **The remote lane** (in the longer-lived version): one job at a time beside the run lane; never launches the measured program locally; a wall cap, with remote cleanup of process groups by pid files on the other machine; a connect probe once per job; bulk transfers wait while a measurement runs (not counted against the cap); a job may free the lane early while its detached work continues; builds that can fall back to the local machine run there when the lane is held and the local machine is idle. It needs from the other machine: ssh with keys, wake-on-LAN, its own build lock, the same toolchain and a status file.

## Failure modes this design answers

- **Killing a job's script orphans the program it launched,** which can then run outside the lock: stop jobs through the queue, and the runner kills the whole process group on a cap.
- **A queue that empties itself:** a gate that refuses every run job in seconds loses the queue. Here refused jobs stay pending and the gate log says why.
- **Stale snapshots:** edit-then-requeue, because the job file holds the command as it was.
- **Waiting on queue order** instead of on the input: use `--needs`.
- **A harness failure mistaken for a result:** a failed job lands in `failed/` with its log; we do not treat it as a data point.

## Status

Written for this repository and tested with trivial jobs (14 synthetic checks, including the command line, both lanes at once, abort and the user step). A long-lived multi-machine deployment will want the extra features listed under "Not included".
