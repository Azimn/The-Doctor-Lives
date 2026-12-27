"""Pinned P99 host baseline; writes only to disposable build/run directories."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import tempfile
import time

COMMIT = 'b4bc05fe32f9ae5b1fa23f106723d6eb6f55cde9'
TREE = '71e4f91a60e8c02d26b0bf42f3bdc506babf689d'
SUBTREE = 'PersonaConsole_v6'
REQUESTS = [dict(method='chat', text='Good morning, doctor.'),
            dict(method='chat', text='What are you working on?'),
            dict(method='chat', text='I disagree with your morality.'),
            dict(method='state'), dict(method='close')]
ENV = dict(PE_TODAY_SEED='0x6060', PE_CLOCK_OVERRIDE_MS='1700000000000',
           PE_RENDER_BACKEND='template')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command(args, cwd, **kwargs):
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True,
                          timeout=300, check=True, **kwargs).stdout


def parse_output(raw):
    records = [json.loads(line) for line in raw.splitlines() if line.strip()]
    replies = [r['reply'] for r in records if isinstance(r.get('reply'), str)]
    states = [r for r in records if r.get('name') and 'turn_count' in r]
    if len(replies) != 3 or len(states) != 1:
        raise ValueError('expected three replies and one state record')
    state = states[0]
    if int(state.get('speech_event_count', 0)) < 3:
        raise ValueError('speech ledger missing or incomplete')
    if not isinstance(state.get('relation_dims', {}).get('trust'), (int, float)):
        raise ValueError('relationship state missing')
    return {'replies': replies, 'state': state}


def run_host(host, cart, work, env):
    # New directory per process: no inherited mutable state or previous turns.
    work.mkdir()
    local_cart = work / cart.name
    shutil.copyfile(cart, local_cart)
    request_text = ''.join(json.dumps(r) + '\n' for r in REQUESTS)
    clock = time.perf_counter()
    output = command(['/usr/bin/time', '-f', '%M', '-o', str(work / 'rss.txt'),
                      str(host), str(local_cart), '--stdio'], work,
                     input=request_text, env=env)
    wall = time.perf_counter() - clock
    metrics = {'process_wall_seconds': wall,
               'peak_rss_kib': int((work / 'rss.txt').read_text().strip()),
               'mutable_files': {str(p.relative_to(work)): p.stat().st_size
                                 for p in work.rglob('*') if p.is_file()
                                 and p not in (local_cart, work / 'rss.txt')}}
    return parse_output(output), metrics


def run(checkout, work, report, save, diagnostic_micro_link=False):
    report['stage'] = 'verify_donor'; save()
    actual = command(['git', 'rev-parse', COMMIT + '^{tree}'], checkout).strip()
    if actual != TREE:
        raise ValueError('pinned donor tree mismatch')
    archive = work / 'source.tar'
    subprocess.run(['git', '-C', str(checkout), 'archive', '-o', str(archive),
                    COMMIT, SUBTREE], check=True, timeout=300)
    subprocess.run(['tar', '-xf', str(archive), '-C', str(work)], check=True, timeout=300)
    src = work / SUBTREE
    report['stage'] = 'build'; save()
    # Preserve pinned Makefile defaults. No optimization flags changed here.
    env = {k: v for k, v in os.environ.items()
           if k not in ('CC', 'CFLAGS', 'CPPFLAGS', 'LDFLAGS', 'MAKEFLAGS', 'MFLAGS')
           and not k.startswith('PE_')}
    env.update(ENV)
    report['compiler'] = command(['cc', '--version'], src, env=env).splitlines()[0]
    # Explicitly separate a build-only diagnostic from the frozen donor
    # baseline. The pinned Micro Makefile omits the translation unit that
    # defines two functions already called by the original engine.
    make_args = ['make']
    if diagnostic_micro_link:
        make_args.append('MICRO_RENDER_CORE_SRC=render/render_backend.c render/prompt_compiler.c')
    report['micro_make_args'] = make_args
    report['micro_replay'] = command(make_args + ['micro_replay_run'], src, env=env)
    if 'PASSED -- Micro Mode template replay deterministic' not in report['micro_replay']:
        raise ValueError('original micro replay did not report pass')
    report['micro_size'] = command(make_args + ['micro_size_report'], src, env=env)
    report['stage'] = 'build_full'; save()
    command(['make', 'build/persona_host'], src, env=env)
    cart = src / 'profiles/pretorius/pretorius.cart'
    report['cartridge'] = {'bytes': cart.stat().st_size, 'sha256': sha(cart)}
    for profile, name in [('micro', 'persona_host_micro'), ('full_template', 'persona_host')]:
        report['stage'] = profile; save()
        host = src / 'build' / name
        first = None
        samples = []
        for i in range(6):
            output, metrics = run_host(host, cart, work / f'{profile}-{i}', env)
            if first is None:
                first = output
            elif output != first:
                raise ValueError(profile + ' nondeterministic output')
            if i:
                samples.append(metrics)
        report['profiles'][profile] = {
            'executable_bytes': host.stat().st_size, 'executable_sha256': sha(host),
            'runs': samples, 'warmup_runs': 1, 'measured_runs': 5,
            'median_process_wall_seconds': statistics.median(x['process_wall_seconds'] for x in samples),
            'max_peak_rss_kib': max(x['peak_rss_kib'] for x in samples),
            'deterministic_replay': True, 'replies': first['replies']}
        save()
    report.update(status='diagnostic_repaired_host_baseline_pass' if diagnostic_micro_link else 'host_baseline_pass', stage='complete'); save()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--checkout', type=Path, required=True)
    p.add_argument('--report', type=Path, required=True)
    p.add_argument('--diagnostic-micro-link', action='store_true', help='build-only diagnostic: include original prompt compiler in Micro source list; not unmodified baseline')
    a = p.parse_args()
    report = dict(status='incomplete', donor_commit=COMMIT, donor_tree=TREE,
                  platform=platform.platform(), machine=platform.machine(), profiles={}, diagnostic_micro_link=a.diagnostic_micro_link)
    output = a.report.resolve()
    checkout = a.checkout.resolve()
    if output == checkout or checkout in output.parents:
        raise ValueError('report must be outside donor checkout')
    def save():
        temp = output.with_name(output.name + '.tmp')
        temp.write_text(json.dumps(report, indent=2) + '\n')
        os.replace(temp, output)
    if output.exists():
        raise FileExistsError(output)
    try:
        with tempfile.TemporaryDirectory(prefix='minimus-p99-') as temp:
            run(checkout, Path(temp), report, save, a.diagnostic_micro_link)
    except BaseException as exc:
        report.update(status='blocked_or_failed', error_type=type(exc).__name__, error=str(exc))
        if isinstance(exc, subprocess.CalledProcessError):
            report.update(stderr=str(exc.stderr)[-8000:], stdout=str(exc.stdout)[-8000:])
        save()
        raise


if __name__ == '__main__':
    main()
