#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Export tables from an Instruments trace (`.trace`) to TSV with `xctrace`.

  python3 xctrace_export.py toc TRACE                     # list the schemas (tables) in the trace
  python3 xctrace_export.py table TRACE SCHEMA [--run 1] [--limit N] [--fmt] [--keep-xml] > table.tsv

`xctrace export --xpath` writes XML in which repeated values are written once with an `id` and
referenced later with `ref`; this tool resolves the references, takes the column names from the
schema, and writes one TSV row per table row. Without --fmt a cell is the raw value (a number of
nanoseconds, say); with --fmt it is the formatted text xctrace shows ("00:01.234.567").

Schema names vary with the template and OS version: run `toc` first and do not assume names.
Exports of real traces can be tens to hundreds of MB: use --limit to look first, and delete the
XML afterwards (it is deleted unless --keep-xml). Do not run it on a machine that is taking
measurements.
"""
import argparse, os, subprocess, sys, tempfile
import xml.etree.ElementTree as ET


def xctrace(*args):
    return subprocess.run(['xcrun', 'xctrace', *args], capture_output=True, text=True)


def toc(trace):
    r = xctrace('export', '--input', trace, '--toc')
    if r.returncode: raise SystemExit(r.stderr.strip() or 'xctrace failed')
    root = ET.fromstring(r.stdout)
    out = []
    for ri, run in enumerate(root.iter('run'), 1):
        for t in run.iter('table'):
            out.append((ri, t.get('schema'), {k: v for k, v in t.attrib.items() if k != 'schema'}))
    return out


def parse_rows(xml_path, use_fmt=False, limit=None):
    """Return (header, generator of rows) from an exported table XML (streaming).

    Every element with an `id`, at any depth, is remembered, so a later `ref` to a nested element
    resolves. An unresolved reference is counted in `stats['unresolved']` and written as an empty cell.
    """
    stats = {'unresolved': 0, 'rows': 0}
    ids = {}

    def gen():
        header = None
        for ev, el in ET.iterparse(xml_path, events=('start', 'end')):
            if ev == 'start' and el.get('id'): ids[el.get('id')] = el
            if ev == 'end' and el.tag == 'schema' and header is None:
                header = [m.text or '' for m in el.iter('mnemonic')]
                yield ('header', header)
            elif ev == 'end' and el.tag == 'row':
                row = []
                for c in el:
                    src = ids.get(c.get('ref')) if c.get('ref') else c
                    if src is None: stats['unresolved'] += 1; row.append(''); continue
                    row.append(cell(src, use_fmt, ids, stats))
                stats['rows'] += 1
                yield ('row', row)
                el.clear()
                if limit and stats['rows'] >= limit: return
    return gen(), stats


def cell(e, use_fmt, ids, stats=None):
    fmt = e.get('fmt')
    if use_fmt and fmt is not None: return fmt
    if e.text and e.text.strip(): return e.text.strip()
    if fmt is not None: return fmt
    kids = [cell(ids.get(k.get('ref'), k) if k.get('ref') else k, use_fmt, ids, stats) for k in e]
    return '/'.join(x for x in kids if x)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('toc').add_argument('trace')
    t = sub.add_parser('table'); t.add_argument('trace'); t.add_argument('schema'); t.add_argument('--run', type=int, default=1)
    t.add_argument('--limit', type=int); t.add_argument('--fmt', action='store_true'); t.add_argument('--keep-xml', action='store_true')
    a = ap.parse_args(argv)
    if a.cmd == 'toc':
        for run, schema, attrs in toc(a.trace): print(f'run {run}\t{schema}\t' + ' '.join(f'{k}={v}' for k, v in attrs.items()))
        return 0
    matches = [s for run, s, _ in toc(a.trace) if run == a.run and s == a.schema]
    if not matches: raise SystemExit(f'no table with schema {a.schema!r} in run {a.run}: run `toc` first')
    if len(matches) > 1: print(f'# warning: {len(matches)} tables share the schema {a.schema!r}; rows from all of them are merged under the first one\'s header', file=sys.stderr)
    xp = f'/trace-toc/run[{a.run}]/data/table[@schema="{a.schema}"]'
    fd, xml = tempfile.mkstemp(suffix='.xml'); os.close(fd)
    try:
        r = xctrace('export', '--input', a.trace, '--xpath', xp, '--output', xml)
        if r.returncode or not os.path.getsize(xml): raise SystemExit(r.stderr.strip() or 'empty export: check the schema name with `toc`')
        gen, stats = parse_rows(xml, a.fmt, a.limit)
        header = None
        for kind, val in gen:
            if kind == 'header': header = val; print('\t'.join(val))
            else: print('\t'.join(x.replace('\t', ' ').replace('\n', ' ') for x in val))
        if stats['rows'] == 0: print(f'# {a.schema}: the table has 0 rows (an empty table is normal for a trace without that activity, for example no compositor events in a headless run)', file=sys.stderr)
        if stats['unresolved']: print(f"# warning: {stats['unresolved']} unresolved reference(s) written as empty cells", file=sys.stderr)
        if a.limit: print('# note: --limit stops parsing, but the whole table was exported to a temporary file first', file=sys.stderr)
    finally:
        if a.keep_xml: print(f'# xml kept at {xml}', file=sys.stderr)
        else: os.unlink(xml)
    return 0


if __name__ == '__main__':
    sys.exit(main())
