#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Summarize a pass dump: passes, draws and the attachment traffic they imply.

Input TSV (header required), one row per pass in submission order, one frame:
  pass  name  kind  width  height  formats  load  store  draws  queue  ended_by
kind: render | compute | blit. formats: comma-separated Metal pixel formats of the attachments
(rgba8Unorm, rgba16Float, depth32Float, ...). load/store: comma-separated actions per attachment
(load, clear, dontcare / store, dontcare). ended_by: free text (why the pass ended).

Output: counts by kind, draws, and an estimate of attachment bytes loaded and stored per frame
(width x height x bytes per pixel for every attachment whose action touches memory). An estimate:
tile-based hardware may compress or skip untouched tiles. Use it to rank passes, not to predict time.

    python3 passdump_summary.py frame.tsv [--top 5]
"""
import argparse, csv, collections

BPP = {'r8Unorm': 1, 'rg8Unorm': 2, 'rgba8Unorm': 4, 'rgba8Unorm_srgb': 4, 'bgra8Unorm': 4, 'bgra8Unorm_srgb': 4,
       'r16Float': 2, 'rg16Float': 4, 'rgba16Float': 8, 'r32Float': 4, 'rg32Float': 8, 'rgba32Float': 16,
       'rg11b10Float': 4, 'rgb10a2Unorm': 4, 'depth16Unorm': 2, 'depth32Float': 4, 'depth32Float_stencil8': 5, 'stencil8': 1}


UNKNOWN = set()


def bpp(f):
    if f not in BPP: UNKNOWN.add(f)
    return BPP.get(f, 4)                           # unknown formats are counted as 4 bytes and reported below


def traffic(row):
    w, h = int(row['width']), int(row['height'])
    fm = [f for f in row['formats'].split(',') if f]; ld = row['load'].split(','); st_ = row['store'].split(',')
    lo = sum(w * h * bpp(f) for f, a in zip(fm, ld) if a == 'load')
    so = sum(w * h * bpp(f) for f, a in zip(fm, st_) if a == 'store')
    return lo, so


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dump'); ap.add_argument('--top', type=int, default=5); a = ap.parse_args(argv)
    rows = list(csv.DictReader(open(a.dump, newline=''), delimiter='\t'))
    kinds = collections.Counter(r['kind'] for r in rows)
    draws = sum(int(r['draws'] or 0) for r in rows if r['kind'] == 'render')
    tr = [(traffic(r) if r['kind'] == 'render' else (0, 0), r) for r in rows]
    L = sum(t[0][0] for t in tr); S = sum(t[0][1] for t in tr)
    print(f"passes {len(rows)} ({', '.join(f'{k} {v}' for k, v in kinds.items())}), render draws {draws}")
    print(f"attachment traffic per frame (estimate): load {L / 1e6:.1f} MB, store {S / 1e6:.1f} MB")
    print(f"largest {a.top} render passes by load+store:")
    for (lo, so), r in sorted(tr, key=lambda t: -(t[0][0] + t[0][1]))[:a.top]:
        print(f"  pass {r['pass']} {r['name']} {r['width']}x{r['height']} load {lo / 1e6:.1f} MB store {so / 1e6:.1f} MB draws {r['draws']} ended by: {r['ended_by']}")
    if UNKNOWN: print('WARNING: unknown pixel formats counted as 4 bytes a pixel: ' + ', '.join(sorted(UNKNOWN)) + ' (print format names, not raw enum text)')
    why = collections.Counter(r['ended_by'] for r in rows if r['kind'] == 'render')
    print('why render passes ended:', '; '.join(f'{k or "?"} x{v}' for k, v in why.most_common(6)))


if __name__ == '__main__':
    main()
