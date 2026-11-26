#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check whether an A/B arm is locked to a scene.

Input: a CSV with columns block,arm,scene (one row per block; `scene` is whatever tag you
give each block: a route state, a camera position, a level name). If the arms are not spread
evenly over the scenes (for example the route repeats with the same period as the phases, so
arm B always gets the heavy scene), every difference you measure carries that scene's bias.

The tool prints the arm-by-scene table, a chi-square statistic against even spread, and a
verdict. Fix a locked design by changing the phase length or the order (ABBA, or a shuffle).

    python3 scenelock.py blocks.csv
"""
import csv, math, sys, collections


def chi2_sf(x, df):
    """P(chi-square with df degrees of freedom >= x): the regularized upper incomplete gamma, for any df."""
    if df <= 0: return 1.0
    a, z = df / 2.0, x / 2.0
    if z <= 0: return 1.0
    if z < a + 1:                                   # series for the lower function
        term = s = 1.0 / a; n = a
        for _ in range(500):
            n += 1; term *= z / n; s += term
            if abs(term) < abs(s) * 1e-14: break
        return max(0.0, 1.0 - s * math.exp(-z + a * math.log(z) - math.lgamma(a)))
    b = z + 1 - a; c = 1e300; d = 1.0 / b; h = d   # continued fraction for the upper function
    for i in range(1, 500):
        an = -i * (i - a); b += 2; d = an * d + b; d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = b + an / c; c = c if abs(c) > 1e-300 else 1e-300; delta = d * c; h *= delta
        if abs(delta - 1) < 1e-14: break
    return min(1.0, h * math.exp(-z + a * math.log(z) - math.lgamma(a)))


def table(rows):
    t = collections.defaultdict(lambda: {'A': 0, 'B': 0})
    for r in rows: t[r['scene']][{'0': 'A', '1': 'B'}.get(r['arm'].strip(), r['arm'].strip().upper())] += 1
    return t


def chi2(t):
    na = sum(v['A'] for v in t.values()); nb = sum(v['B'] for v in t.values()); n = na + nb
    x = 0.0
    for v in t.values():
        s = v['A'] + v['B']
        for arm, tot in (('A', na), ('B', nb)):
            e = s * tot / n
            if e: x += (v[arm] - e) ** 2 / e
    return x, len(t) - 1


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1: raise SystemExit(__doc__)
    rows = list(csv.DictReader(open(argv[0], newline='')))
    t = table(rows)
    print(f"{'scene':20} {'A':>4} {'B':>4}")
    for s, v in sorted(t.items()): print(f"{s:20} {v['A']:4d} {v['B']:4d}")
    x, df = chi2(t)
    p = chi2_sf(x, df)
    print(f'chi-square {x:.2f}, df {df}, p = {p:.3f}')
    locked = df > 0 and p < 0.05
    print('LOCKED: the arms are not evenly spread over the scenes; change phase length or order' if locked
          else 'ok: no evidence the arms are locked to scenes (small samples prove little: also read the table)')
    return 1 if locked else 0


if __name__ == '__main__':
    sys.exit(main())
