#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare two images with a constant-reference guard.

Reads binary PPM (P6), PGM (P5) or a raw 8-bit RGBA/BGRA dump with --raw WxH. Prints
  - whether each image is CONSTANT (every pixel identical): a constant reference makes any
    exactness check trivially pass and any timing meaningless; the tool exits 2 on it
  - the number of differing pixels, the maximum and mean absolute channel difference
  - the bounding box of the differences

    python3 pixdiff.py reference.ppm candidate.ppm
    python3 pixdiff.py a.raw b.raw --raw 1280x720
Exit status: 0 identical, 1 differs, 2 a constant image was found (guard), 3 a format or size error.
"""
import sys


def read(path, raw=None):
    d = open(path, 'rb').read()
    if raw:
        w, h = raw; return w, h, 4, d[:w * h * 4]
    if d[:2] not in (b'P6', b'P5'): print(f'{path}: not a binary PPM/PGM (use --raw WxH for raw dumps)', file=sys.stderr); sys.exit(3)
    ch = 3 if d[:2] == b'P6' else 1
    tok, i = [], 2
    while len(tok) < 3:
        while d[i:i + 1].isspace(): i += 1
        if d[i:i + 1] == b'#':
            while d[i:i + 1] != b'\n': i += 1
            continue
        j = i
        while not d[j:j + 1].isspace(): j += 1
        tok.append(int(d[i:j])); i = j
    i += 1
    w, h, mx = tok
    if mx > 255: print(f'{path}: 16-bit images are not supported', file=sys.stderr); sys.exit(3)
    return w, h, ch, d[i:i + w * h * ch]


def constant(w, h, ch, px):
    first = px[:ch]
    return all(px[i:i + ch] == first for i in range(0, len(px), ch))


def compare(a, b):
    (w, h, ch, pa), (w2, h2, ch2, pb) = a, b
    if (w, h, ch) != (w2, h2, ch2): print('images differ in size or channels', file=sys.stderr); sys.exit(3)
    n = mx = tot = 0; x0 = y0 = 10 ** 9; x1 = y1 = -1
    for p in range(w * h):
        o = p * ch; dmax = 0
        for c in range(ch):
            dd = abs(pa[o + c] - pb[o + c]); dmax = max(dmax, dd); tot += dd
        if dmax:
            n += 1; mx = max(mx, dmax); x, y = p % w, p // w
            x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x), max(y1, y)
    return n, mx, tot / (w * h * ch), (x0, y0, x1, y1) if n else None


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    raw = None
    if '--raw' in argv:
        i = argv.index('--raw'); w, h = argv[i + 1].lower().split('x'); raw = (int(w), int(h)); del argv[i:i + 2]
    if len(argv) != 2: raise SystemExit(__doc__)
    a, b = read(argv[0], raw), read(argv[1], raw)
    ca, cb = constant(*a), constant(*b)
    for name, c in ((argv[0], ca), (argv[1], cb)):
        if c: print(f'GUARD: {name} is a CONSTANT image: exactness is trivial and timing meaningless')
    n, mx, mean, box = compare(a, b)
    print(f'differing pixels {n}, max channel difference {mx}, mean {mean:.4f}' + (f', box {box}' if box else ''))
    return 2 if (ca or cb) else (1 if n else 0)


if __name__ == '__main__':
    sys.exit(main())
