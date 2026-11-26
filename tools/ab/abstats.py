#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Paired A/B statistics from a table of blocks.

Input: a CSV with a header. Required columns: `block` (integer, run order) and `arm`
(A or B; 0 or 1 also accepted). Every other numeric column is a metric (frame_ms,
gpu_busy, mcycles, mj, ...). One row per block: a phase of an in-run A/B or one run.

Blocks are paired greedily left to right: two consecutive blocks with different arms
form one pair, so an ABBA order gives (A,B) (B,A) (A,B) ... Pairing is what cancels
drift. For each metric the tool reports, over the pairs, the per-pair difference
(B - A): its median and mean, a t-interval on the MEAN difference, a bootstrap interval on the MEDIAN difference, and the percent
change against the A mean. `noise` means the 95 % interval crosses zero.

Use --aa when both arms are the same build: the result is the noise floor, and an
interval that excludes zero is a harness bug, not a finding.
--target D prints how many pairs are needed to detect a mean difference of D (95 % confidence, 80 % power; allow about 1.6 times as many for the median).

    python3 abstats.py blocks.csv [--skip 2] [--metric frame_ms --metric mj] [--aa] [--target 0.1]
"""
import argparse, csv, math, random, statistics as st, sys

T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
       11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093,
       20: 2.086, 25: 2.060, 30: 2.042}


def tcrit(df):
    if df in T95: return T95[df]
    if df > 30: return 1.96
    lo = max(k for k in T95 if k < df); hi = min(k for k in T95 if k > df)
    return T95[lo] + (T95[hi] - T95[lo]) * (df - lo) / (hi - lo)


def read_blocks(path):
    rows = []
    with open(path, newline='') as f:
        for r in csv.DictReader(f):
            arm = r['arm'].strip().upper()
            arm = {'0': 'A', '1': 'B'}.get(arm, arm)
            if arm not in ('A', 'B'): raise SystemExit(f"block {r['block']}: arm must be A or B, got {r['arm']!r}")
            row = {'block': int(r['block']), 'arm': arm}
            for k, v in r.items():
                if k in ('block', 'arm') or v is None or v.strip() == '': continue
                try: row[k] = float(v)
                except ValueError: pass
            rows.append(row)
    return sorted(rows, key=lambda r: r['block'])


def pairs(rows):
    out, i = [], 0
    while i + 1 < len(rows):
        a, b = rows[i], rows[i + 1]
        if a['arm'] != b['arm'] and b['block'] == a['block'] + 1:
            out.append((a, b) if a['arm'] == 'A' else (b, a)); i += 2
        else: i += 1
    return out


def boot_ci(d, n=4000, seed=1):
    rnd = random.Random(seed)
    ms = sorted(st.median([rnd.choice(d) for _ in d]) for _ in range(n))
    return ms[int(0.025 * n)], ms[int(0.975 * n) - 1]


def analyse(prs, metric):
    d = [b[metric] - a[metric] for a, b in prs if metric in a and metric in b]
    if len(d) < 2: return None
    amean = st.mean(a[metric] for a, b in prs if metric in a and metric in b)
    sd = st.stdev(d); se = sd / math.sqrt(len(d)); t = tcrit(len(d) - 1)
    lo, hi = boot_ci(d)
    return dict(n=len(d), a=amean, b=st.mean(b[metric] for a, b in prs if metric in a and metric in b),
                med=st.median(d), mean=st.mean(d), t_lo=st.mean(d) - t * se, t_hi=st.mean(d) + t * se,
                b_lo=lo, b_hi=hi, sd=sd, pct=100 * st.median(d) / amean if amean else float('nan'))


def pairs_needed(sd, delta, z_alpha=1.96, z_power=0.8416):
    """Pairs to detect a true mean difference `delta` with 95 % confidence and 80 % power (for the mean; allow ~1.6x for the median)."""
    return math.ceil(((z_alpha + z_power) * sd / abs(delta)) ** 2) if delta else float('inf')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('blocks'); ap.add_argument('--skip', type=int, default=0, help='drop blocks with block number below this (warm-up)')
    ap.add_argument('--metric', action='append'); ap.add_argument('--aa', action='store_true')
    ap.add_argument('--target', type=float, help='difference to resolve, in each metric\'s unit')
    a = ap.parse_args(argv)
    rows = [r for r in read_blocks(a.blocks) if r['block'] >= a.skip]
    prs = pairs(rows)
    metrics = a.metric or sorted({k for r in rows for k in r if k not in ('block', 'arm')})
    print(f"{'A/A (noise floor)' if a.aa else 'A/B'}: {len(rows)} blocks, {len(prs)} pairs (B - A)")
    if len(prs) < 6: print('WARNING: fewer than 6 pairs: intervals are very wide')
    print(f"{'metric':14} {'A mean':>10} {'B mean':>10} {'median d':>10} {'t 95 %':>20} {'boot 95 %':>20} {'%':>7}  verdict")
    bad = False
    for m in metrics:
        r = analyse(prs, m)
        if not r: print(f'{m:14} too few pairs'); continue
        noise = r['b_lo'] <= 0 <= r['b_hi']
        v = 'noise' if noise else ('B higher' if r['b_lo'] > 0 else 'B lower')
        if a.aa and not noise: v += '  << A/A excludes zero: harness bug'; bad = True
        print(f"{m:14} {r['a']:10.3f} {r['b']:10.3f} {r['med']:+10.3f} [{r['t_lo']:+8.3f},{r['t_hi']:+8.3f}] [{r['b_lo']:+8.3f},{r['b_hi']:+8.3f}] {r['pct']:+6.1f}%  {v}"
              + (f"   pairs for target: {pairs_needed(r['sd'], a.target)}" if a.target else ''))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
