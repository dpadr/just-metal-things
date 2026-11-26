#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Load guard: find phases of a run that other processes spoiled.

  python3 loadguard.py sample --out samples.tsv [--interval 5] [--top 12]    # run beside the measurement; stop with Ctrl-C
  python3 loadguard.py check samples.tsv blocks.csv [--ignore PATTERN]... [--threshold 100] [--seconds 30]

`sample` appends one line per process per sample: `epoch<TAB>pid<TAB>cpu_percent<TAB>command`, taken
from the instantaneous CPU column of `top` (a second reading of two, so it is not a lifetime
average). It costs about one second of `top` per sample: do not sample faster than every few
seconds, and keep it light while measuring.

`check` reads the samples and a blocks CSV with columns block,t_start,t_end (epoch seconds, as in
splitstate.py) and reports every block in which the CPU of **other** processes (everything not
matching an --ignore name, which should name the measured program and the sampler itself; matched against the process's base name, with `*` wildcards allowed) stayed at or
above --threshold percent of one core for --seconds or more. Exit 1 if any block is spoiled: invalidate
those blocks (an in-run A/B drops only the pairs they touch) and say why.

What it catches: a desk script, an indexer, a media-analysis daemon, a backup or a software update
that runs during a phase. Sample the whole run, not only the measured program.
"""
import argparse, collections, fnmatch, subprocess, sys, time


def parse_top(text):
    """Parse the LAST sample of `top -l 2` output: lines `PID %CPU COMMAND`."""
    lines = text.splitlines(); idx = [i for i, l in enumerate(lines) if l.strip().startswith('PID')]
    out = []
    if not idx: return out
    for l in lines[idx[-1] + 1:]:
        p = l.split(None, 2)
        if len(p) == 3 and p[0].isdigit():
            try: out.append((int(p[0]), float(p[1]), p[2].strip()))
            except ValueError: pass
    return out


def sample(out, interval, top):
    with open(out, 'a') as f:
        while True:
            r = subprocess.run(['top', '-l', '2', '-s', '1', '-n', str(top), '-o', 'cpu', '-stats', 'pid,cpu,command'], capture_output=True, text=True)
            t = time.time()
            for pid, cpu, cmd in parse_top(r.stdout): f.write(f'{t:.0f}\t{pid}\t{cpu}\t{cmd}\n')
            f.flush(); time.sleep(max(0.0, interval - 1))


def check(samples, blocks, ignore, threshold, seconds):
    rows = [l.rstrip('\n').split('\t', 3) for l in open(samples) if l.count('\t') >= 3]
    by_t = collections.defaultdict(list)
    for t, pid, cpu, cmd in rows: by_t[float(t)].append((float(cpu), cmd))
    bad = []
    import csv
    for b in csv.DictReader(open(blocks, newline='')):
        t0, t1 = float(b['t_start']), float(b['t_end']); run = 0.0; worst = 0.0; last = None; off = collections.Counter()
        for t in sorted(x for x in by_t if t0 <= x <= t1):
            other = [(c, n) for c, n in by_t[t] if not any(fnmatch.fnmatch(n.split('/')[-1].strip(), i) for i in ignore)]
            tot = sum(c for c, _ in other)
            if tot >= threshold:
                run += (t - last) if last is not None else 0.0
                worst = max(worst, run)
                for c, n in other: off[n] += c
            else: run = 0.0
            last = t
        if worst >= seconds: bad.append((b['block'], worst, off.most_common(3)))
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('sample'); s.add_argument('--out', required=True); s.add_argument('--interval', type=float, default=5); s.add_argument('--top', type=int, default=12)
    c = sub.add_parser('check'); c.add_argument('samples'); c.add_argument('blocks'); c.add_argument('--ignore', action='append', default=['top'])
    c.add_argument('--threshold', type=float, default=100); c.add_argument('--seconds', type=float, default=30)
    a = ap.parse_args(argv)
    if a.cmd == 'sample':
        try: sample(a.out, a.interval, a.top)
        except KeyboardInterrupt: return 0
    bad = check(a.samples, a.blocks, a.ignore, a.threshold, a.seconds)
    for blk, secs, off in bad: print(f'block {blk} SPOILED: other processes >= {a.threshold:.0f} % for {secs:.0f} s; top: ' + ', '.join(f'{n} ({c:.0f})' for n, c in off))
    print(f'{len(bad)} spoiled block(s)')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
