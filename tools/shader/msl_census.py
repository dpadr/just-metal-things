#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Census of MSL source: operation counts and the patterns the cards describe.

    python3 msl_census.py file.metal|dir ...  > census.tsv

One row per file with line counts, call counts (sample, fma, isnan, trunc, select, discard,
atomics, function constants), subscripted stores (any `x[i] = ...`, device or local), loops, and counts of source-level patterns:

  flush      `fabs(x) < FLT_MIN` style denormal flushes                (denormal-flush-before-operation)
  nanchain   a compare OR-ed with `isnan` tests on a line               (nan-aware-compare-chains)
  nanguard   `select(..., isnan(...))` on a coordinate                  (nan-guards-on-sample-coordinates)
  truncint   `int(trunc(x))` / `uint(max(trunc(x), 0))`                 (trunc-before-int-conversion)
  flatidx    `a[i >> 2][i & 3]`                                         (flat-index-reads)
  carried    bool variables declared outside a loop and assigned inside (a hint for flag-driven-dispatch-specialization)

These are textual counts, not proofs: they tell you where to look and how often, before any
build. `carried` is heuristic (brace matching on comment-stripped source).
"""
import os, re, sys

CALLS = {'sample': r'\.sample\s*\(', 'fma': r'\bfma\s*\(', 'isnan': r'\bisnan\s*\(', 'trunc': r'\btrunc\s*\(',
         'select': r'\bselect\s*\(', 'discard': r'\bdiscard_fragment\s*\(', 'atomic': r'\batomic_\w+', 'fconst': r'function_constant'}
PATTERNS = {
    'flush': re.compile(r'\b(?:fabs|abs)\s*\([^()]*\)\s*<\s*FLT_MIN'),
    'nanchain': re.compile(r'(?:isnan\s*\([^)]*\)\s*\|\|[^;]*(?:>=|<=|<|>|==)|(?:>=|<=|<|>|==)[^;|]*\|\|\s*isnan\s*\()'),
    'nanguard': re.compile(r'select\s*\([^;]*isnan\s*\('),
    'truncint': re.compile(r'\b(?:u?int)\s*\(\s*(?:max\s*\(\s*)?trunc\s*\('),
    'flatidx': re.compile(r'\[[^\]\[]*>>\s*2\s*\]\s*\[[^\]\[]*&\s*3\s*\]'),
}
LOOP = re.compile(r'\b(?:for|while)\s*\(')


def strip(src):
    src = re.sub(r'/\*.*?\*/', ' ', src, flags=re.S)
    return re.sub(r'//[^\n]*', '', src)


def loop_bodies(src):
    for m in LOOP.finditer(src):
        i, depth = m.end(), 1
        while i < len(src) and depth:                       # skip the loop header parentheses
            depth += (src[i] == '(') - (src[i] == ')'); i += 1
        while i < len(src) and src[i] in ' \t\r\n': i += 1
        if i >= len(src) or src[i] != '{': continue
        j, d = i + 1, 1
        while j < len(src) and d:
            d += (src[j] == '{') - (src[j] == '}'); j += 1
        yield m.start(), src[i + 1:j - 1]


def carried_flags(src):
    n = 0
    for start, body in loop_bodies(src):
        before = src[:start]
        for name in set(re.findall(r'\bbool\s+(\w+)\s*(?:=|;)', before)):
            if re.search(rf'\b{name}\s*=(?!=)', body): n += 1
    return n


def census(path):
    raw = open(path, errors='replace').read(); src = strip(raw)
    row = {'file': path, 'lines': raw.count('\n') + 1}
    for k, p in CALLS.items(): row[k] = len(re.findall(p, src))
    row['loops'] = len(LOOP.findall(src))
    row['subscript_store'] = len(re.findall(r'\b\w+\s*\[[^\]]*\]\s*(?:[-+*/|&^]?=)(?!=)', src))
    for k, p in PATTERNS.items(): row[k] = len(p.findall(src))
    row['carried'] = carried_flags(src)
    return row


def walk(args):
    for a in args:
        if os.path.isdir(a):
            for d, _, fs in os.walk(a):
                for f in sorted(fs):
                    if f.endswith(('.metal', '.msl')): yield os.path.join(d, f)
        else: yield a


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv: raise SystemExit(__doc__)
    rows = [census(p) for p in walk(argv)]
    if not rows: raise SystemExit('no .metal files found')
    cols = list(rows[0])
    print('\t'.join(cols))
    for r in rows: print('\t'.join(str(r[c]) for c in cols))
    tot = {c: sum(r[c] for r in rows) for c in cols[1:]}
    print('# total\t' + '\t'.join(str(tot[c]) for c in cols[1:]), file=sys.stderr)


if __name__ == '__main__':
    main()
