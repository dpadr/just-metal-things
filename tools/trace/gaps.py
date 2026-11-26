#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Idle gaps per frame from per-encoder GPU start and end times.

Input CSV: frame,encoder,start_us,end_us   (any consistent time base; the order of frames is the
numeric order of `frame`). Export it from a trace, from commit-feedback timestamps or from
per-encoder timestamp counters.

Per frame the tool reports
  span      first start to last end
  busy      the union of the encoder intervals (overlaps counted once)
  idle      span - busy: idle gaps inside the frame
  lead      this frame's first start minus the previous frame's last end: idle at frame start
            (negative: the GPU was still finishing the last frame; reported as 0)
  gaps      the largest in-frame gaps with the encoder they follow
Busy is the honest GPU number. A span includes idle gaps, so never read a span as busy time.

    python3 gaps.py encoders.csv [--top 3]  > gaps.tsv
"""
import argparse, csv, collections, sys


def union(iv):
    iv = sorted(iv); out = []
    for s, e in iv:
        if out and s <= out[-1][1]: out[-1][1] = max(out[-1][1], e)
        else: out.append([s, e])
    return out


def frames(path):
    fr = collections.defaultdict(list)
    for r in csv.DictReader(open(path, newline='')):
        fr[int(r['frame'])].append((float(r['start_us']), float(r['end_us']), r['encoder']))
    return dict(sorted(fr.items()))


def analyse(fr, top=3):
    prev_end, res = None, []
    for f, es in fr.items():
        u = union([(s, e) for s, e, _ in es]); first, last = u[0][0], u[-1][1]
        busy = sum(e - s for s, e in u); span = last - first
        gaps = sorted(((u[i + 1][0] - u[i][1], u[i][1]) for i in range(len(u) - 1)), reverse=True)[:top]
        names = {e: n for s, e, n in es}
        res.append(dict(frame=f, span=span, busy=busy, idle=span - busy,
                        lead=max(0.0, first - prev_end) if prev_end is not None else 0.0,
                        gaps=';'.join(f'{g:.0f}us after {names.get(t, "?")}' for g, t in gaps)))
        prev_end = last
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('encoders'); ap.add_argument('--top', type=int, default=3); a = ap.parse_args(argv)
    res = analyse(frames(a.encoders), a.top)
    w = csv.writer(sys.stdout, delimiter='\t'); w.writerow(['frame', 'span_us', 'busy_us', 'idle_us', 'lead_us', 'largest_gaps'])
    for r in res: w.writerow([r['frame'], f"{r['span']:.0f}", f"{r['busy']:.0f}", f"{r['idle']:.0f}", f"{r['lead']:.0f}", r['gaps']])
    import statistics as st
    if res: print(f"# median span {st.median(r['span'] for r in res):.0f} us, busy {st.median(r['busy'] for r in res):.0f} us, "
                  f"idle in frame {st.median(r['idle'] for r in res):.0f} us, idle at frame start {st.median(r['lead'] for r in res[1:] or res):.0f} us (first frame excluded)", file=sys.stderr)


if __name__ == '__main__':
    main()
