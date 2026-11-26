#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""In-run A/B phase schedule, and frame log to blocks.

An in-run A/B flips a switch every N frames inside one run, so both arms share the launch,
the load, the heat and the route. This tool defines the schedule (so the app and the analysis
agree) and turns a per-frame log into the blocks CSV that abstats.py reads.

  python3 abphase.py schedule 12 [--order abba|alt]          # prints the arm of each phase
  python3 abphase.py blocks frames.csv --phase-frames 300 [--order abba] [--skip-frames 75]

frames.csv: a header and one row per frame with a `frame` column (integer, from 0) and numeric
metric columns (frame_ms, gpu_ms, ...). Phase = frame // phase_frames. The first `skip-frames`
of each phase are dropped (the switch needs a moment to take effect). Output per phase:
block,arm,<median of each metric>.

Orders: abba (A B B A A B B A ...) cancels a linear drift; alt (A B A B ...) is fragile when the
route repeats with the phase period (see scenelock.py).
"""
import argparse, csv, statistics as st, sys


def arm(phase, order='abba'):
    if order not in ('abba', 'alt'): raise SystemExit(f'--order must be abba or alt, not {order!r}')
    if order == 'alt': return 'AB'[phase % 2]
    return 'AB'[(phase % 4) in (1, 2)]


def blocks(path, phase_frames, order='abba', skip=0):
    rows = list(csv.DictReader(open(path, newline='')))
    cols = [c for c in rows[0] if c not in ('frame', 'arm')]      # the arm comes from the schedule, not from the log
    by = {}
    for r in rows:
        f = int(r['frame']); ph, off = divmod(f, phase_frames)
        if off < skip: continue
        by.setdefault(ph, []).append(r)
    out = []
    for ph, rs in sorted(by.items()):
        o = {'block': ph, 'arm': arm(ph, order)}
        for c in cols:
            v = [float(r[c]) for r in rs if r[c] not in ('', None)]
            if v: o[c] = st.median(v)
        out.append(o)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('schedule'); s.add_argument('phases', type=int); s.add_argument('--order', default='abba')
    b = sub.add_parser('blocks'); b.add_argument('frames'); b.add_argument('--phase-frames', type=int, required=True)
    b.add_argument('--order', default='abba'); b.add_argument('--skip-frames', type=int, default=0)
    a = ap.parse_args(argv)
    if a.cmd == 'schedule': print(' '.join(arm(i, a.order) for i in range(a.phases)))
    else:
        res = blocks(a.frames, a.phase_frames, a.order, a.skip_frames)
        cols = list(dict.fromkeys(k for r in res for k in r))
        w = csv.DictWriter(sys.stdout, cols); w.writeheader(); [w.writerow(r) for r in res]


if __name__ == '__main__':
    main()
