#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""jobqueue: a small, file-based work queue for measurement machines.

One GPU run at a time. A runner takes jobs in order and holds one lock for the whole job.
Lanes: run, build, quick (hard time cap, goes first), user (a step only a person can do:
nothing submitted after it starts until `done <id>`), remote (its own lock, its own runner
thread, beside the main lane). Gates (free disk, a command that must succeed) are checked
before a run job starts. Holds pause the main lane (not the remote lane). `--then-wait` stops
the queue after a job until released. A job that `--needs` a file waits in `deferred/` until the
file exists.

State lives in one directory (JQ_DIR, default ./.jq):
  pending/ running/ done/ failed/ deferred/  one `<id>.job` file per job (header lines, then the command)
  logs/<id>.log   output of each job        inbox/<owner>.md   one line per finished job
  locks/main locks/remote  a directory per lock, with an `owner` file    holds/<name>   a hold
  abort/<id>      ask the runner to stop a running job (abort/ALL stops whatever runs; remove it afterwards)
  holds.log       who held and released      queue.conf   optional settings (see below)

queue.conf (one setting per line, '#' comments):
  min_free_gb: 20 /path          no run job starts under 20 GB free on that path
  gate: some-shell-command       must exit 0 before a run job starts (thermal, power, load ...)
  quick_max: 300   remote_max: 3600
  kill_grace: 60                 seconds between the polite stop (SIGTERM) and a forced kill (SIGKILL)
                                 when a job is capped or aborted; 0 = never force-kill

Commands (options come BEFORE the `--` that starts the command):
  submit <kind> <owner> <tag> [--cwd D] [--needs FILE]... [--then-wait] [--task T] [--desc TEXT] -- <command...>
  runner [--once] [--poll S]     process jobs (--once: one pass, for tests and cron)
  status | log <id> | cancel <id> | abort <id|ALL> | done <id> | requeue <id> | hold [name] | release [name|wait] [--user] | doctor
Kinds: run build quick user remote.
"""
import argparse, os, shlex, shutil, signal, subprocess, sys, threading, time
from pathlib import Path

KINDS = ('run', 'build', 'quick', 'user', 'remote')
STATES = ('pending', 'running', 'done', 'failed', 'deferred', 'logs', 'inbox', 'holds', 'abort', 'locks')


def qdir():
    d = Path(os.environ.get('JQ_DIR', '.jq'))
    for s in STATES: (d / s).mkdir(parents=True, exist_ok=True)
    return d


def now(): return time.strftime('%F %T')


def conf(q):
    c = {'gate': [], 'quick_max': 300.0, 'remote_max': 3600.0, 'kill_grace': 60.0, 'min_free': []}
    p = q / 'queue.conf'
    if p.exists():
        for line in p.read_text().splitlines():
            line = line.split('#', 1)[0].strip()
            if not line or ':' not in line: continue
            k, v = (x.strip() for x in line.split(':', 1))
            if k == 'gate': c['gate'].append(v)
            elif k == 'min_free_gb': g, _, path = v.partition(' '); c['min_free'].append((float(g), path.strip() or '.'))
            elif k in ('quick_max', 'remote_max', 'kill_grace'): c[k] = float(v)
    return c


def log_hold(q, text):
    with (q / 'holds.log').open('a') as f: f.write(f'{now()} {text}\n')


# ---- job files -------------------------------------------------------------------------------
def parse(path):
    j = {'path': path, 'id': path.stem, 'needs': []}
    cmd = []
    for line in path.read_text().splitlines():
        if line.startswith('# '):
            k, _, v = line[2:].partition(': ')
            if k == 'needs': j['needs'].append(v)
            else: j[k] = v
        else: cmd.append(line)
    j['cmd'] = '\n'.join(cmd).strip()
    return j


def write_job(path, j):
    head = [f"# {k}: {j[k]}" for k in ('owner', 'tag', 'kind', 'task', 'desc', 'cwd', 'then', 'submitted', 'requeued', 'exit', 'pid', 'started', 'ended') if j.get(k)]
    head += [f'# needs: {n}' for n in j.get('needs', [])]
    path.write_text('\n'.join(head + [j['cmd']]) + '\n')


def submit(q, kind, owner, tag, cmd, cwd=None, needs=(), then_wait=False, task='', desc=''):
    """`cmd` is a string run by the shell, or a list of arguments (quoted for you)."""
    if kind not in KINDS: raise SystemExit(f'kind must be one of {KINDS}')
    if not isinstance(cmd, str): cmd = shlex.join(cmd)
    workdir = Path(cwd or os.getcwd()).resolve()
    if not workdir.is_dir(): raise SystemExit(f'--cwd {workdir} is not a directory')
    needs = [str(Path(n).resolve()) for n in needs]            # relative to the submitter, not the runner
    base = f"{time.strftime('%Y%m%d-%H%M%S')}-{owner}-{tag}"; jid, n = base, 1
    while any((q / s / f'{jid}.job').exists() for s in ('pending', 'running', 'done', 'failed', 'deferred')): n += 1; jid = f'{base}.{n}'
    j = dict(owner=owner, tag=tag, kind=kind, task=task, desc=desc, cwd=str(workdir),
             then='wait' if then_wait else '', submitted=now(), needs=needs, cmd=cmd)
    dest = 'deferred' if any(not Path(x).exists() for x in needs) else 'pending'
    write_job(q / dest / f'{jid}.job', j)
    return jid


# ---- locks and holds -------------------------------------------------------------------------
def pid_alive(pid):
    try: os.kill(int(pid), 0); return True
    except (OSError, ValueError, TypeError): return False


def lock_state(lock):
    if not lock.exists(): return 'free', None
    o = lock / 'owner'
    pid = o.read_text().split()[0] if o.exists() and o.read_text().split() else None
    return ('held' if pid_alive(pid) else 'stale'), (o.read_text().strip() if o.exists() else '')


def take(lock, text):
    try: lock.mkdir()
    except FileExistsError: return False
    (lock / 'owner').write_text(f'{os.getpid()} {text}\n'); return True


def holds(q): return sorted(p.name for p in (q / 'holds').iterdir())


def set_hold(q, name, who): (q / 'holds' / name).write_text(f'{who} {now()}\n'); log_hold(q, f'hold {name} by {who}')


def release(q, name, user=False):
    names = [h for h in holds(q) if h == name or (name == 'wait' and h.startswith('wait:'))]
    if not names: print('no such hold'); return 1
    for h in names:
        if h.startswith('user') and not user: print(f'{h} is a user hold: release --user'); return 1
        (q / 'holds' / h).unlink(); log_hold(q, f'release {h}')
    return 0


# ---- running ----------------------------------------------------------------------------------
def gates_ok(q, c):
    for gb, path in c['min_free']:
        if shutil.disk_usage(path).free / 1e9 < gb: return f'free disk under {gb} GB on {path}'
    for g in c['gate']:
        if subprocess.run(g, shell=True, capture_output=True).returncode: return f'gate failed: {g}'
    return None


def stop_group(p, grace):
    os.killpg(p.pid, signal.SIGTERM)
    try: p.wait(timeout=grace if grace else None)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL); p.wait()          # last resort: a force-killed GPU client can wedge the machine


def execute(q, j, cap, lock, grace):
    jid = j['id']; src = j['path']; run = q / 'running' / f'{jid}.job'
    j['started'] = now(); write_job(run, j); src.unlink()
    logf = open(q / 'logs' / f'{jid}.log', 'w')
    env = dict(os.environ, JQ_LOCKED='1', JQ_JOB=jid, JQ_DIR=str(q))
    try:
        p = subprocess.Popen(j['cmd'], shell=True, cwd=j.get('cwd') or None, stdout=logf, stderr=subprocess.STDOUT, env=env, start_new_session=True)
    except OSError as e:
        logf.write(f'# could not start: {e}\n'); p = None; rc = 127
    if p:
        j['pid'] = str(p.pid); write_job(run, j)
        t0 = time.time(); rc = None; why = ''
        while rc is None:
            try: rc = p.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                if cap and time.time() - t0 > cap: why, rc = f'capped after {cap:.0f} s', 124
                elif (q / 'abort' / jid).exists() or (q / 'abort' / 'ALL').exists(): why, rc = 'aborted by abort file', 125
                if why:
                    stop_group(p, grace); logf.write(f'\n# {why}\n')
                    (q / 'abort' / jid).unlink(missing_ok=True)
    logf.close()
    j['exit'] = str(rc); j['ended'] = now()
    write_job(q / ('done' if rc == 0 else 'failed') / f'{jid}.job', j); run.unlink()
    with (q / 'inbox' / f"{j['owner']}.md").open('a') as f: f.write(f"- {now()} {jid} {j['kind']} exit {rc}: {j.get('desc') or j['tag']}\n")
    if j.get('then') == 'wait': set_hold(q, f'wait:{jid}', 'queue (then-wait)')
    shutil.rmtree(lock, ignore_errors=True)
    return rc


def undefer(q):
    for p in sorted((q / 'deferred').glob('*.job')):
        j = parse(p)
        if all(Path(n).exists() for n in j['needs']): shutil.move(p, q / 'pending' / p.name)


def run_once(q, lane='main'):
    """Start at most one job; return its id or None. Lane 'main' takes run/build/quick/user, 'remote' takes remote jobs."""
    c = conf(q); undefer(q)
    remote = lane == 'remote'
    lock = q / 'locks' / ('remote' if remote else 'main')
    if not remote and holds(q): return None
    st, _ = lock_state(lock)
    if st == 'stale': shutil.rmtree(lock, ignore_errors=True); log_hold(q, f'cleared stale {lock.name} lock')
    elif st == 'held': return None
    jobs = [parse(p) for p in sorted((q / 'pending').glob('*.job'))]
    jobs = [j for j in jobs if (j['kind'] == 'remote') == remote]
    if not remote:
        user = [j['id'] for j in jobs if j['kind'] == 'user']
        if user: jobs = [j for j in jobs if j['id'] < user[0]]       # a user step blocks everything submitted after it
    if not jobs: return None
    jobs.sort(key=lambda j: (j['kind'] != 'quick', j['id']))        # quick first, then submission order
    j = jobs[0]
    if j['kind'] == 'run' and (reason := gates_ok(q, c)):
        with (q / 'logs' / 'gates.log').open('a') as f: f.write(f"{now()} {j['id']} waits: {reason}\n")
        return None
    if not take(lock, f"{j['owner']}-{j['tag']} ({j['kind']}, {j['id']})"): return None
    cap = c['quick_max'] if j['kind'] == 'quick' else (c['remote_max'] if remote else None)
    execute(q, j, cap, lock, c['kill_grace'])
    return j['id']


def runner(q, once=False, poll=5):
    if os.nice(0) > 0 and not os.environ.get('JQ_ALLOW_NICE'):
        raise SystemExit('refusing to run at nice > 0: every job and measurement would inherit it (set JQ_ALLOW_NICE=1 to override)')
    (q / 'runner.pid').write_text(str(os.getpid()))
    stop = threading.Event()
    def lane(name):
        while not stop.is_set():
            if not run_once(q, name):
                if once: return
                stop.wait(poll)
            elif once: return
    t = threading.Thread(target=lane, args=('remote',), daemon=True); t.start()      # its own lane, beside the main one
    try: lane('main')
    except KeyboardInterrupt: pass
    stop.set()
    if once: t.join()


# ---- status, doctor ---------------------------------------------------------------------------
def status(q):
    print(f'queue {q}  {now()}')
    print('holds:', ', '.join(holds(q)) or 'none')
    print('main lock:', *lock_state(q / 'locks' / 'main')); print('remote lock:', *lock_state(q / 'locks' / 'remote'))
    for s in ('running', 'pending', 'deferred'):
        for p in sorted((q / s).glob('*.job')):
            j = parse(p); print(f"{s:9} {j['id']}  [{j['kind']}]  {j.get('desc') or ''}" + ('  [then wait]' if j.get('then') else ''))
    for s in ('done', 'failed'):
        for p in sorted((q / s).glob('*.job'))[-3:]:
            j = parse(p); print(f"{s:9} {j['id']}  exit {j.get('exit')}")


def doctor(q):
    fails = 0
    def check(ok, text):
        nonlocal fails
        print(('PASS ' if ok else 'FAIL ') + text); fails += (not ok)
    c = conf(q)
    run = [parse(p) for p in (q / 'running').glob('*.job')]
    st, owner = lock_state(q / 'locks' / 'main')
    check(st != 'stale', 'the main lock is not stale' + (f' ({owner})' if st == 'stale' else ''))
    check(not ([j for j in run if j['kind'] != 'remote'] and st == 'free'), 'a running job has the main lock')
    check(all(pid_alive(j.get('pid')) for j in run), 'running jobs have a live process')
    rp = q / 'runner.pid'; check(rp.exists() and pid_alive(rp.read_text().strip()), 'a runner is alive')
    check(os.nice(0) == 0, f'this shell is at normal priority (nice {os.nice(0)}): a runner started from a niced or background shell passes its nice to every job')
    for g in c['min_free']: check(shutil.disk_usage(g[1]).free / 1e9 >= g[0], f'free disk above {g[0]} GB on {g[1]}')
    for g in c['gate']: check(subprocess.run(g, shell=True, capture_output=True).returncode == 0, f'gate passes now: {g}')
    for p in (q / 'deferred').glob('*.job'):
        j = parse(p); miss = [n for n in j['needs'] if not Path(n).exists()]
        print(f"INFO deferred {j['id']} waits for {', '.join(miss)}")
    for p in (q / 'abort').glob('*'): print(f'INFO abort file {p.name} is waiting (ALL is not cleared automatically)')
    for h in holds(q): print(f"INFO hold {h}: {(q / 'holds' / h).read_text().strip()}")
    return fails


def split_at_dashes(argv):
    """Options before `--`, the command after it: argparse cannot do this with a remainder positional."""
    if '--' in argv:
        i = argv.index('--'); return argv[:i], argv[i + 1:]
    return argv, []


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('submit'); s.add_argument('kind'); s.add_argument('owner'); s.add_argument('tag')
    s.add_argument('--cwd'); s.add_argument('--needs', action='append', default=[]); s.add_argument('--then-wait', action='store_true')
    s.add_argument('--task', default=''); s.add_argument('--desc', default='')
    r = sub.add_parser('runner'); r.add_argument('--once', action='store_true'); r.add_argument('--poll', type=float, default=5)
    for n in ('status', 'doctor'): sub.add_parser(n)
    for n in ('log', 'cancel', 'requeue', 'abort', 'done'): sub.add_parser(n).add_argument('id')
    h = sub.add_parser('hold'); h.add_argument('name', nargs='?', default='user-play'); h.add_argument('--who', default='user')
    rl = sub.add_parser('release'); rl.add_argument('name', nargs='?', default='user-play'); rl.add_argument('--user', action='store_true')
    opts, command = split_at_dashes(argv)
    a = ap.parse_args(opts)
    q = qdir()
    if a.cmd == 'submit':
        if not command: raise SystemExit('submit needs a command after `--`')
        print(submit(q, a.kind, a.owner, a.tag, command, a.cwd, a.needs, a.then_wait, a.task, a.desc))
    elif a.cmd == 'runner': runner(q, a.once, a.poll)
    elif a.cmd == 'status': status(q)
    elif a.cmd == 'doctor': return 1 if doctor(q) else 0
    elif a.cmd == 'log': print((q / 'logs' / f'{a.id}.log').read_text())
    elif a.cmd == 'cancel':
        for s_ in ('pending', 'deferred'):
            p = q / s_ / f'{a.id}.job'
            if p.exists(): p.unlink(); print('cancelled'); return 0
        print('not pending or deferred'); return 1
    elif a.cmd == 'done':
        p = q / 'pending' / f'{a.id}.job'
        if not p.exists() or parse(p)['kind'] != 'user': print('not a pending user step'); return 1
        j = parse(p); j['exit'] = '0'; j['ended'] = now(); write_job(q / 'done' / p.name, j); p.unlink(); print('done'); return 0
    elif a.cmd == 'abort':
        run = [parse(p)['id'] for p in (q / 'running').glob('*.job')]
        if a.id != 'ALL' and a.id not in run: print('that job is not running: nothing to abort'); return 1
        (q / 'abort' / a.id).write_text(now()); print('abort requested: the running job is stopped within a second or so (exit 125); abort/ALL is not cleared automatically')
    elif a.cmd == 'requeue':
        for s_ in ('failed', 'done', 'deferred'):
            p = q / s_ / f'{a.id}.job'
            if p.exists():
                j = parse(p); j['requeued'] = now()
                for k in ('exit', 'pid', 'ended', 'started'): j.pop(k, None)
                dest = 'deferred' if any(not Path(x).exists() for x in j['needs']) else 'pending'
                write_job(q / dest / p.name, j); p.unlink(); print('requeued'); return 0
        print('no such job'); return 1
    elif a.cmd == 'hold': set_hold(q, a.name, a.who)
    elif a.cmd == 'release': return release(q, a.name, a.user)
    return 0


if __name__ == '__main__':
    sys.exit(main())
