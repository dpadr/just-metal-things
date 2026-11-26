#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""How much of a pass's vertex time runs beside the previous passes' fragment time.

Input CSV: frame,pass,stage,start_us,end_us   with stage in {vertex,fragment,compute}. One row per
stage interval of a pass, in submission order of `pass` within a frame (pass is an integer).
Export it from a Metal System Trace's per-stage tables; if mesh or task work is unlabelled in your
trace, attribute it to its encoder's vertex stage first or the vertex share is badly under-counted.

For each pass the tool prints its vertex time and the part of it that overlaps the union of all
EARLIER passes' fragment intervals in the same frame. A frame summary gives the total.
Near zero in a GPU-bound frame with independent passes means something serializes the stages
(see the alias-flush-scope and relaxed-barriers-stage-overlap cards).

    python3 stage_overlap.py stages.csv
"""
import csv, collections, sys


def union(iv):
    iv = sorted(iv); out = []
    for s, e in iv:
        if out and s <= out[-1][1]: out[-1][1] = max(out[-1][1], e)
        else: out.append([s, e])
    return out


def overlap(a, b):
    ua, ub, t, j = union(a), union(b), 0.0, 0
    for s, e in ua:
        for s2, e2 in ub:
            t += max(0.0, min(e, e2) - max(s, s2))
    return t


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1: raise SystemExit(__doc__)
    fr = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))
    for r in csv.DictReader(open(argv[0], newline='')):
        fr[int(r['frame'])][int(r['pass'])][r['stage']].append((float(r['start_us']), float(r['end_us'])))
    print('frame\tpass\tvertex_us\tvertex_beside_earlier_fragment_us\tshare')
    tv = to = 0.0
    for f, passes in sorted(fr.items()):
        ps = sorted(passes); earlier = []
        for p in ps:
            v = passes[p].get('vertex', []); vt = sum(e - s for s, e in union(v)) if v else 0.0
            ov = overlap(v, earlier) if v and earlier else 0.0
            if v: print(f'{f}\t{p}\t{vt:.0f}\t{ov:.0f}\t{(ov / vt if vt else 0):.2f}')
            tv += vt; to += ov
            earlier += passes[p].get('fragment', [])
    print(f'# total vertex {tv:.0f} us, beside earlier fragment {to:.0f} us ({100 * to / tv if tv else 0:.0f} %)', file=sys.stderr)


if __name__ == '__main__':
    main()
