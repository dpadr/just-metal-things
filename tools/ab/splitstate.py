#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Split a 1 Hz hardware-state log by A/B block: busy share, clock, cycles and energy per frame.

Inputs
  blocks CSV: block,arm,t_start,t_end,frames   (times in seconds on the same clock as the state log)
  state  CSV: t,mhz,active[,watts][,temp]      (one row about every second; `active` is the busy share 0..1;
                                                `watts` is GPU power; `temp` is die temperature)
Output: a CSV with block,arm,busy,mhz,mcycles_per_frame[,mj_per_frame][,temp],seconds,
ready for abstats.py (merge with frame-time columns by block).

For each block, rows within [t_start + trim, t_end - trim] are averaged. Then
  mcycles_per_frame = mean(mhz * active) * seconds / frames        (MHz x seconds = M cycles)
  mj_per_frame      = mean(watts) * seconds / frames * 1000
Cycles are what the change did; milliseconds are what the governor did with it.

    python3 splitstate.py blocks.csv state.csv [--trim 1] > split.csv
"""
import argparse, csv, statistics as st, sys


def load(path):
    with open(path, newline='') as f: return list(csv.DictReader(f))


def split(blocks, state, trim=1.0):
    st_rows = [{k: float(v) for k, v in r.items() if v not in (None, '')} for r in state]
    out = []
    for b in blocks:
        t0, t1, frames = float(b['t_start']), float(b['t_end']), float(b['frames'])
        rows = [r for r in st_rows if t0 + trim <= r['t'] <= t1 - trim]
        if not rows or frames <= 0:
            print(f"warning: block {b['block']} skipped (no state rows in its window, or frames <= 0)", file=sys.stderr); continue
        T = t1 - t0
        o = {'block': b['block'], 'arm': b['arm'], 'busy': st.mean(r['active'] for r in rows),
             'mhz': st.mean(r['mhz'] for r in rows),
             'mcycles_per_frame': st.mean(r['mhz'] * r['active'] for r in rows) * T / frames}
        if all('watts' in r for r in rows): o['mj_per_frame'] = st.mean(r['watts'] for r in rows) * T / frames * 1000
        if all('temp' in r for r in rows): o['temp'] = st.mean(r['temp'] for r in rows)
        o['seconds'] = T
        out.append(o)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('blocks'); ap.add_argument('state'); ap.add_argument('--trim', type=float, default=1.0)
    a = ap.parse_args(argv)
    res = split(load(a.blocks), load(a.state), a.trim)
    if not res: raise SystemExit('no block overlaps the state log')
    cols = list(dict.fromkeys(k for r in res for k in r))
    w = csv.DictWriter(sys.stdout, cols); w.writeheader(); [w.writerow(r) for r in res]


if __name__ == '__main__':
    main()
