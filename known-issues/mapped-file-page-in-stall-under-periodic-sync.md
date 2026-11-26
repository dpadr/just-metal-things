# Page-ins of a mapped file stall, and can deadlock, under the system's periodic disk sync

**Kind:** OS behaviour (explained from a kernel debug kit)  **Status:** reported; the cause below comes from reading a kernel debug kit and has not been independently verified

> **Filed as:** not yet filed. **File this:** copy the template in [REPORTING.md](REPORTING.md), attach the smallest repro, and record the Feedback number here.

## Symptom

An app whose working memory is a file-backed mapping (so that clean pages can be dropped for free) shows a periodic stutter about every 30 seconds, and in about one of four long runs a freeze. The cause, read from a kernel debug kit: the system's periodic disk sync holds the file system's lock on the mapped file while waiting on a page the app is reading from it, a lock-order deadlock that is not GPU-specific.

## Seen on

macOS 27, M2-class Mac, a file-backed mapping of several gigabytes on a 16 GB machine.

## Smallest repro

A process that maps a multi-gigabyte file, touches it continuously from several threads, and runs for several minutes; look for a periodic stall near the sync interval.

## Workaround

Use anonymous memory with an application-managed pager instead of a file-backed mapping (it uses about 1 GB more real RAM, not the 6 GB its footprint suggests, because footprint counts compressed memory at full size). Gate runs on free disk: low free space also changes how such mappings behave.

## Me too

If you see this too, **file your own report** referencing the number above (with your machine, OS and a log), then add your number to this list. A comment on someone else's report does not count the same way. Reports so far: none.

## Feedback

Not filed from here. See [REPORTING.md](REPORTING.md); record the number in "Filed as" above.
