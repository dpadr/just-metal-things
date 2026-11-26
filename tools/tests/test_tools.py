# SPDX-License-Identifier: MIT
"""Small self-checks for the Python tools, on synthetic data. Run: python3 -m unittest discover tools/tests"""
import csv, os, subprocess, sys, tempfile, unittest, random

HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(T, 'ab')); sys.path.insert(0, os.path.join(T, 'trace')); sys.path.insert(0, os.path.join(T, 'shader'))
import abstats, splitstate, scenelock, gaps, stage_overlap, msl_census


def w(path, rows, cols):
    with open(path, 'w', newline='') as f:
        c = csv.writer(f); c.writerow(cols); c.writerows(rows)


class Tools(unittest.TestCase):
    def setUp(self): self.d = tempfile.mkdtemp()

    def p(self, n): return os.path.join(self.d, n)

    def test_abstats_finds_effect_and_aa_is_noise(self):
        r = random.Random(3); rows = []
        for b in range(40):                      # ABBA order, B is 0.5 ms faster, drift + noise
            arm = 'AB'[(b % 4) in (1, 2)]
            rows.append([b, arm, 20 + 0.01 * b + r.gauss(0, 0.2) - (0.5 if arm == 'B' else 0)])
        w(self.p('ab.csv'), rows, ['block', 'arm', 'frame_ms'])
        prs = abstats.pairs(abstats.read_blocks(self.p('ab.csv')))
        res = abstats.analyse(prs, 'frame_ms')
        self.assertLess(res['b_hi'], 0); self.assertAlmostEqual(res['med'], -0.5, delta=0.2)
        rows = [[b, 'AB'[(b % 4) in (1, 2)], 20 + r.gauss(0, 0.2)] for b in range(40)]
        w(self.p('aa.csv'), rows, ['block', 'arm', 'frame_ms'])
        res = abstats.analyse(abstats.pairs(abstats.read_blocks(self.p('aa.csv'))), 'frame_ms')
        self.assertLessEqual(res['b_lo'], 0); self.assertGreaterEqual(res['b_hi'], 0)
        self.assertEqual(abstats.pairs_needed(0.5, 0.1), 197)

    def test_splitstate_cycles(self):
        w(self.p('b.csv'), [[0, 'A', 0, 10, 300]], ['block', 'arm', 't_start', 't_end', 'frames'])
        w(self.p('s.csv'), [[t, 1000, 0.5, 4.0] for t in range(0, 11)], ['t', 'mhz', 'active', 'watts'])
        res = splitstate.split(splitstate.load(self.p('b.csv')), splitstate.load(self.p('s.csv')), 1.0)
        self.assertAlmostEqual(res[0]['mcycles_per_frame'], 1000 * 0.5 * 10 / 300)
        self.assertAlmostEqual(res[0]['mj_per_frame'], 4.0 * 10 / 300 * 1000)

    def test_scenelock(self):
        rows = [{'arm': 'A', 'scene': 'light'}] * 8 + [{'arm': 'B', 'scene': 'heavy'}] * 8
        self.assertTrue(scenelock.chi2(scenelock.table(rows))[0] > 3.84)
        rows = [{'arm': a, 'scene': s} for s in ('x', 'y') for a in 'AB' for _ in range(4)]
        self.assertAlmostEqual(scenelock.chi2(scenelock.table(rows))[0], 0.0)

    def test_gaps_and_overlap(self):
        w(self.p('e.csv'), [[1, 'a', 0, 100], [1, 'b', 150, 300], [2, 'a', 400, 500]], ['frame', 'encoder', 'start_us', 'end_us'])
        r = gaps.analyse(gaps.frames(self.p('e.csv')))
        self.assertEqual((r[0]['span'], r[0]['busy'], r[0]['idle']), (300, 250, 50)); self.assertEqual(r[1]['lead'], 100)
        self.assertEqual(stage_overlap.overlap([(10, 50)], [(0, 30), (40, 100)]), 30)

    def test_census_counts_patterns(self):
        src = """
        float f(float x, float y, texture2d<float> t, sampler s, float2 uv, constant float4 *m, uint i) {
            bool flag = false;
            for (uint k = 0; k < 4; ++k) { if (x > 1.0) flag = true; }
            float a = fabs(x) < FLT_MIN ? 0.0 : x;
            bool c = x >= y || isnan(x) || isnan(y);
            int n = int(trunc(x));
            float v = m[i >> 2][i & 3];
            return a + t.sample(s, select(uv, float2(0), isnan(uv))).x;
        }"""
        open(self.p('t.metal'), 'w').write(src)
        r = msl_census.census(self.p('t.metal'))
        self.assertEqual((r['flush'], r['nanchain'], r['truncint'], r['flatidx'], r['nanguard'], r['carried']), (1, 1, 1, 1, 1, 1))

    def test_pixdiff_guard(self):
        px = os.path.join(T, 'bench', 'pixdiff.py')
        open(self.p('c.ppm'), 'wb').write(b'P6\n2 2\n255\n' + bytes([5, 5, 5] * 4))
        open(self.p('v.ppm'), 'wb').write(b'P6\n2 2\n255\n' + bytes(range(12)))
        self.assertEqual(subprocess.run([sys.executable, px, self.p('c.ppm'), self.p('v.ppm')], capture_output=True).returncode, 2)
        self.assertEqual(subprocess.run([sys.executable, px, self.p('v.ppm'), self.p('v.ppm')], capture_output=True).returncode, 0)



class Extra(unittest.TestCase):
    def test_abphase_and_passdump(self):
        import abphase, passdump_summary
        self.assertEqual([abphase.arm(i) for i in range(8)], list('ABBAABBA'))
        d = tempfile.mkdtemp(); f = os.path.join(d, 'f.csv')
        w(f, [[i, 10.0 + (i // 100)] for i in range(400)], ['frame', 'frame_ms'])
        b = abphase.blocks(f, 100, 'abba', 10)
        self.assertEqual([x['arm'] for x in b], list('ABBA')); self.assertEqual(b[2]['frame_ms'], 12.0)
        t = os.path.join(d, 'p.tsv')
        open(t, 'w').write('pass\tname\tkind\twidth\theight\tformats\tload\tstore\tdraws\tqueue\tended_by\n'
                           '0\tshadow\trender\t100\t100\tdepth32Float\tclear\tstore\t10\t0\tdependency\n'
                           '1\tmain\trender\t100\t100\trgba8Unorm,depth32Float\tclear,load\tstore,dontcare\t5\t0\tdependency\n')
        rows = list(__import__('csv').DictReader(open(t), delimiter='\t'))
        self.assertEqual(passdump_summary.traffic(rows[0]), (0, 40000)); self.assertEqual(passdump_summary.traffic(rows[1]), (40000, 40000))


class Xctrace(unittest.TestCase):
    def test_parse_rows_resolves_refs(self):
        sys.path.insert(0, os.path.join(T, 'trace')); import xctrace_export as xe
        xml = ('<?xml version="1.0"?><trace-query-result><node xpath="x"><schema name="s"><col><mnemonic>start</mnemonic></col>'
               '<col><mnemonic>name</mnemonic></col></schema>'
               '<row><start-time id="1" fmt="00:00.001">1000</start-time><string id="2" fmt="Encoder A">Encoder A</string></row>'
               '<row><start-time id="3" fmt="00:00.002">2000</start-time><string ref="2"/></row></node></trace-query-result>')
        p = os.path.join(tempfile.mkdtemp(), 't.xml'); open(p, 'w').write(xml)
        gen, stats = xe.parse_rows(p); out = list(gen)
        self.assertEqual(out[0], ('header', ['start', 'name']))
        self.assertEqual([r for k, r in out if k == 'row'], [['1000', 'Encoder A'], ['2000', 'Encoder A']])
        g2, _ = xe.parse_rows(p, use_fmt=True); self.assertEqual([r for k, r in g2 if k == 'row'][1][0], '00:00.002')
        nested = ('<trace-query-result><node><schema name="s"><col><mnemonic>a</mnemonic></col><col><mnemonic>b</mnemonic></col></schema>'
                  '<row><thread id="1"><tid id="2" fmt="7">7</tid></thread><x ref="9"/></row><row><tid ref="2"/><y ref="1"/></row></node></trace-query-result>')
        q = os.path.join(tempfile.mkdtemp(), 'n.xml'); open(q, 'w').write(nested)
        g3, st3 = xe.parse_rows(q); rows = [r for k, r in g3 if k == 'row']
        self.assertEqual(rows[1][0], '7'); self.assertEqual(st3['unresolved'], 1)           # nested id resolved; ref 9 never defined


class Compiled(unittest.TestCase):
    def test_compiled_census(self):
        import compiled_census as cc
        p = os.path.join(tempfile.mkdtemp(), 's.tsv')
        open(p, 'w').write('shader\tregisters\tspill_bytes\tinstructions\ttime_us\na\t128\t176\t900\t300\nb\t40\t0\t200\t100\nc\t128\t0\t500\t100\n')
        s = cc.summary(cc.load(p), 128)
        self.assertEqual((s['n'], s['spill'], s['ceiling'], s['both']), (3, 1, 2, 1)); self.assertAlmostEqual(s['spill_share'], 60.0)


class Guard(unittest.TestCase):
    def test_parse_and_check(self):
        import loadguard as lg
        top = 'Processes: 1\nPID    %CPU COMMAND\n1  5.0 old\n\nProcesses: 2\nPID    %CPU COMMAND         \n12  136.7 measured\n99  120.5 some daemon\n'
        self.assertEqual(lg.parse_top(top), [(12, 136.7, 'measured'), (99, 120.5, 'some daemon')])
        d = tempfile.mkdtemp(); s = os.path.join(d, 's.tsv'); b = os.path.join(d, 'b.csv')
        open(s, 'w').write(''.join(f'{t}\t{1 if t < 100 else 99}\t{150 if t >= 100 else 3}\t{"measured" if t < 100 else "indexer"}\n' for t in range(0, 200, 5)))
        w(b, [[0, 0, 100], [1, 100, 200]], ['block', 't_start', 't_end'])
        bad = lg.check(s, b, ['measured', 'top'], 100, 30)
        self.assertEqual([x[0] for x in bad], ['1'])


class Fixes(unittest.TestCase):
    def test_scenelock_large_tables_and_pvalue(self):
        import scenelock
        self.assertAlmostEqual(scenelock.chi2_sf(3.84, 1), 0.05, delta=0.002)
        self.assertAlmostEqual(scenelock.chi2_sf(18.31, 10), 0.05, delta=0.002)
        self.assertAlmostEqual(scenelock.chi2_sf(21.03, 12), 0.05, delta=0.002)
        rows = [{'arm': 'A', 'scene': f's{i}'} for i in range(14)] * 3 + [{'arm': 'B', 'scene': f's{i}'} for i in range(14, 28)] * 3
        x, df = scenelock.chi2(scenelock.table(rows)); self.assertGreater(df, 10); self.assertLess(scenelock.chi2_sf(x, df), 0.05)

    def test_abphase_ignores_arm_column_and_loadguard_exact_names(self):
        import abphase, loadguard as lg
        d = tempfile.mkdtemp(); f = os.path.join(d, 'f.csv')
        w(f, [[i, 'A', 10.0] for i in range(40)], ['frame', 'arm', 'frame_ms'])
        self.assertEqual([x['arm'] for x in abphase.blocks(f, 10, 'abba')], list('ABBA'))
        s = os.path.join(d, 's.tsv'); b = os.path.join(d, 'b.csv')
        open(s, 'w').write(''.join(f'{t}\t5\t150\t/usr/bin/desktop-thing\n' for t in range(0, 100, 5)))
        w(b, [[0, 0, 100]], ['block', 't_start', 't_end'])
        self.assertEqual(len(lg.check(s, b, ['top'], 100, 30)), 1)         # "top" no longer matches "desktop-thing"
        self.assertEqual(len(lg.check(s, b, ['desktop-*'], 100, 30)), 0)

    def test_passdump_unknown_formats_reported(self):
        import passdump_summary as ps
        ps.UNKNOWN.clear(); ps.traffic({'width': '10', 'height': '10', 'formats': 'MTLPixelFormat(rawValue: 70)', 'load': 'load', 'store': 'store'})
        self.assertTrue(ps.UNKNOWN)


if __name__ == '__main__':
    unittest.main()
