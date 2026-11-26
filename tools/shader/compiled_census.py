#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Census of compiled-shader statistics: who spills, who sits at the register ceiling, who owns the time.

Input: a TSV or CSV with a header and one row per shader (or pipeline), columns:
  shader        an identifier (any string)
  registers     registers per thread (from a disassembly, a profiler or a pipeline statistic)
  spill_bytes   bytes spilled (0 if none)
  instructions  instruction count (optional)
  time_us       GPU time attributed to this shader per frame (optional, from a trace or a bench)
Extra columns are kept in the ranking output. Where the numbers come from is your toolchain's
business: the Xcode GPU debugger's shader profile, a disassembler over a serialized pipeline,
or another source. Say which in your notes: statistics may not exist for every pipeline form
(for example specialized-from-a-flexible-base against compiled whole), so do not assume numbers
read from one form apply to the form you time.

Output: a summary (how many shaders spill, how many are at or above --ceiling registers, the
share of time they own) and the top --top shaders ranked by spill first, then registers, then
time. Rank by spill and registers before instruction count: spill is usually the cost.

    python3 compiled_census.py stats.tsv [--ceiling 128] [--top 10]
"""
import argparse, csv, sys


def load(path):
    text = open(path, newline='').read()
    dialect = csv.excel_tab if text.split('\n', 1)[0].count('\t') >= text.split('\n', 1)[0].count(',') else csv.excel
    rows = []
    for r in csv.DictReader(text.splitlines(), dialect=dialect):
        o = dict(r)
        for k in ('registers', 'spill_bytes', 'instructions', 'time_us'):
            try: o[k] = float(r.get(k) or 0)
            except ValueError: o[k] = 0.0
        rows.append(o)
    return rows


def summary(rows, ceiling):
    tot = sum(r['time_us'] for r in rows) or 0.0
    spill = [r for r in rows if r['spill_bytes'] > 0]
    top = [r for r in rows if r['registers'] >= ceiling]
    share = lambda xs: 100 * sum(r['time_us'] for r in xs) / tot if tot else float('nan')
    return dict(n=len(rows), spill=len(spill), spill_share=share(spill), ceiling=len(top), ceiling_share=share(top),
                both=len([r for r in spill if r['registers'] >= ceiling]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('stats'); ap.add_argument('--ceiling', type=int, default=128); ap.add_argument('--top', type=int, default=10)
    a = ap.parse_args(argv)
    rows = load(a.stats); s = summary(rows, a.ceiling)
    print(f"{s['n']} shaders; {s['spill']} spill ({s['spill_share']:.0f} % of attributed time); "
          f"{s['ceiling']} at or above {a.ceiling} registers ({s['ceiling_share']:.0f} % of time); {s['both']} both")
    print(f"{'shader':24} {'regs':>5} {'spill B':>8} {'instr':>7} {'time us':>9}")
    extra = [k for k in rows[0] if k not in ('shader', 'registers', 'spill_bytes', 'instructions', 'time_us')] if rows else []
    if extra: print('   extra: ' + ', '.join(extra))
    for r in sorted(rows, key=lambda r: (-r['spill_bytes'], -r['registers'], -r['time_us']))[:a.top]:
        print(f"{r['shader'][:24]:24} {r['registers']:5.0f} {r['spill_bytes']:8.0f} {r['instructions']:7.0f} {r['time_us']:9.0f}" + ''.join(f'  {r.get(k, "")}' for k in extra))


if __name__ == '__main__':
    main()
