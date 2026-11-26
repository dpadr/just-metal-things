# SPDX-License-Identifier: MIT
"""Checks for tools/queue/jobqueue.py with trivial shell jobs. Run: python3 -m unittest discover tools/tests"""
import os, subprocess, sys, tempfile, time, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'queue'))
import jobqueue as jq


class Queue(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()); os.environ['JQ_DIR'] = str(self.d / 'q'); self.q = jq.qdir()

    def sub(self, kind, tag, cmd, **kw): return jq.submit(self.q, kind, 'me', tag, cmd, cwd=str(self.d), **kw)

    def test_order_and_quick_first(self):
        out = self.d / 'order.txt'
        a = self.sub('run', 'a', f'echo a >> {out}'); time.sleep(1.1)
        b = self.sub('quick', 'b', f'echo b >> {out}')
        self.assertEqual(jq.run_once(self.q), b); self.assertEqual(jq.run_once(self.q), a)
        self.assertEqual(out.read_text().split(), ['b', 'a'])

    def test_failure_goes_to_failed_and_inbox(self):
        j = self.sub('run', 'bad', 'exit 3'); jq.run_once(self.q)
        self.assertTrue((self.q / 'failed' / f'{j}.job').exists())
        self.assertIn('exit 3', (self.q / 'inbox' / 'me.md').read_text())
        self.assertFalse((self.q / 'locks' / 'main').exists())

    def test_hold_blocks_and_user_hold_needs_user(self):
        self.sub('run', 'a', 'true'); jq.set_hold(self.q, 'user-play', 'me')
        self.assertIsNone(jq.run_once(self.q))
        self.assertEqual(jq.release(self.q, 'user-play', user=False), 1)
        self.assertEqual(jq.release(self.q, 'user-play', user=True), 0)
        self.assertIsNotNone(jq.run_once(self.q))

    def test_then_wait(self):
        a = self.sub('run', 'a', 'true', then_wait=True); self.sub('run', 'b', 'true')
        jq.run_once(self.q); self.assertEqual(jq.holds(self.q), [f'wait:{a}'])
        self.assertIsNone(jq.run_once(self.q)); jq.release(self.q, 'wait'); self.assertIsNotNone(jq.run_once(self.q))

    def test_needs_file_defers_until_present(self):
        f = self.d / 'input.bin'; j = self.sub('run', 'a', 'true', needs=[str(f)])
        self.assertTrue((self.q / 'deferred' / f'{j}.job').exists()); self.assertIsNone(jq.run_once(self.q))
        f.write_text('x'); self.assertEqual(jq.run_once(self.q), j)

    def test_quick_cap_kills_process_tree(self):
        (self.q / 'queue.conf').write_text('quick_max: 1\n')
        j = self.sub('quick', 'slow', 'sleep 30'); t = time.time(); jq.run_once(self.q)
        self.assertLess(time.time() - t, 10)
        self.assertIn('exit: 124', (self.q / 'failed' / f'{j}.job').read_text())

    def test_gate_and_stale_lock(self):
        (self.q / 'queue.conf').write_text('gate: false\n'); self.sub('run', 'a', 'true')
        self.assertIsNone(jq.run_once(self.q))
        (self.q / 'queue.conf').write_text('')
        lock = self.q / 'locks' / 'main'; lock.mkdir(); (lock / 'owner').write_text('99999999 ghost\n')
        self.assertEqual(jq.lock_state(lock)[0], 'stale'); self.assertIsNotNone(jq.run_once(self.q))

    def test_user_step_blocks_later_jobs_including_quick(self):
        before = self.sub('run', 'before', 'true'); time.sleep(1.1)
        u = self.sub('user', 'reboot', 'true'); time.sleep(1.1)
        self.sub('quick', 'later_quick', 'true'); self.sub('run', 'later', 'true')
        self.assertEqual(jq.run_once(self.q), before)              # submitted before the step: runs
        self.assertIsNone(jq.run_once(self.q))                     # the step blocks everything after it, quick jobs too
        self.assertEqual(jq.main(['done', u]), 0)                  # `done` releases it
        self.assertIsNotNone(jq.run_once(self.q))

    def test_abort_file_stops_running_job(self):
        import threading
        j = self.sub('run', 'slow', 'sleep 30')
        threading.Timer(1.0, lambda: (self.q / 'abort' / j).write_text('x')).start()
        t = time.time(); jq.run_once(self.q)
        self.assertLess(time.time() - t, 10); self.assertIn('exit: 125', (self.q / 'failed' / f'{j}.job').read_text())
        self.assertFalse((self.q / 'locks' / 'main').exists())

    def test_command_line_submit_keeps_options_before_the_dashes(self):
        f = self.d / 'input.bin'
        out = subprocess.run([sys.executable, str(Path(jq.__file__)), 'submit', 'run', 'me', 'cli', '--cwd', str(self.d), '--needs', str(f),
                              '--then-wait', '--', 'echo', 'a b', '&&', 'true'], capture_output=True, text=True, env=dict(os.environ, JQ_DIR=str(self.q)))
        jid = out.stdout.strip(); self.assertEqual(out.returncode, 0, out.stderr)
        j = jq.parse(self.q / 'deferred' / f'{jid}.job')                  # --needs honoured: deferred
        self.assertEqual(j['then'], 'wait'); self.assertEqual(j['cwd'], str(self.d.resolve())); self.assertEqual(j['needs'], [str(f.resolve())])
        self.assertIn("'a b'", j['cmd'])                                  # arguments quoted

    def test_missing_cwd_fails_the_job_not_the_runner(self):
        j = self.sub('run', 'a', 'true'); p = self.q / 'pending' / f'{j}.job'
        job = jq.parse(p); job['cwd'] = str(self.d / 'gone'); jq.write_job(p, job)
        self.assertEqual(jq.run_once(self.q), j); self.assertTrue((self.q / 'failed' / f'{j}.job').exists())
        self.assertFalse((self.q / 'locks' / 'main').exists())

    def test_abort_all_and_kill_grace(self):
        (self.q / 'queue.conf').write_text('kill_grace: 1\n')
        j = self.sub('run', 'stubborn', "trap '' TERM; sleep 30")
        import threading; threading.Timer(1.0, lambda: (self.q / 'abort' / 'ALL').write_text('x')).start()
        t = time.time(); jq.run_once(self.q)
        self.assertLess(time.time() - t, 15); self.assertIn('exit: 125', (self.q / 'failed' / f'{j}.job').read_text())
        self.assertEqual(jq.main(['abort', 'nosuchjob']), 1)

    def test_remote_lane_runs_beside_the_main_lane(self):
        r = self.sub('remote', 'slow', 'sleep 3'); m = self.sub('run', 'fast', 'true')
        os.environ['JQ_ALLOW_NICE'] = '1'; jq.runner(self.q, once=True)
        a = jq.parse(self.q / 'done' / f'{m}.job'); b = jq.parse(self.q / 'done' / f'{r}.job')
        self.assertLessEqual(a['ended'], b['ended'])
        self.assertTrue(a['started'] <= b['ended'])

    def test_remote_lane_is_separate(self):
        r = self.sub('remote', 'build', 'true'); self.sub('run', 'a', 'true')
        self.assertEqual(jq.run_once(self.q, 'remote'), r); self.assertIsNotNone(jq.run_once(self.q))


if __name__ == '__main__':
    unittest.main()
