"""Matched text workload resource measurement; Linux GNU time only."""
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time

import numpy as np
from replay import HERE, PretoriusRecurrentSubstrate, advance, source_check, export
from test_text_replay import TEXT, records, streams
from test_migration import compare_arrays
from durable import import_npz, unpack, return_npz

FLAGS=['-std=c99','-O2','-ffp-contract=off','-fno-fast-math','-Wall','-Wextra','-Werror']

def worker(source, output):
    source_check();net=PretoriusRecurrentSubstrate.load(source)
    for i in range(96,160):
        start=time.perf_counter();advance(net,i);print(f'{time.perf_counter()-start:.9f}')
    net.save(output)


def run(work):
    source_check();net=PretoriusRecurrentSubstrate()
    for i in range(96):advance(net,i)
    source=work/'source.npz';net.save(source)
    initial=work/'initial.minp';import_npz(source,initial);meta,_=unpack(initial.read_bytes())
    ops=work/'text.ops';streams(net.encoder,net.encoder.scalar_keys,records(TEXT,64,96),work/'vector.ops',ops)
    exe=work/'probe';compiler=os.environ.get('CC','cc')
    subprocess.run([compiler,*FLAGS,str(HERE/'resource_probe.c'),str(HERE/'encoder.c'),'-lm','-o',str(exe)],check=True)
    arms={};finals={};env={**os.environ,'OPENBLAS_NUM_THREADS':'1'}
    for kind in ('python','native'):
        runs=[];samples=[]
        for rep in range(6):
            output=work/f'{kind}-{rep}.out';rss=work/'rss.txt'
            cmd=([sys.executable,__file__,'--worker',str(source),str(output)] if kind=='python' else [str(exe),str(initial),str(ops),str(output)])
            start=time.perf_counter();p=subprocess.run(['/usr/bin/time','-f','%M','-o',str(rss),*cmd],env=env,capture_output=True,text=True,check=True);wall=time.perf_counter()-start
            values=[float(x) for x in p.stdout.splitlines()];assert len(values)==64 and min(values)>=0
            if rep:runs.append({'operation_wall':sum(values),'process_wall':wall,'peak_rss_kib':int(rss.read_text().strip())});samples.extend(values)
            if kind=='native':
                m,raw=unpack(output.read_bytes());assert m==meta
                if rep:assert output.read_bytes()==finals[kind].read_bytes()
            else:
                if rep:assert compare_arrays(PretoriusRecurrentSubstrate.load(output),PretoriusRecurrentSubstrate.load(finals[kind]))==dict.fromkeys(('v','rate','bias','w','eligibility','motor_w','motor_b','probabilities'),0.)
            finals[kind]=output
        arms[kind]={'runs':runs,'median_operation_wall':statistics.median(x['operation_wall'] for x in runs),'pooled_operation_p95':float(np.percentile(samples,95)),'median_process_wall':statistics.median(x['process_wall'] for x in runs),'peak_rss_kib':max(x['peak_rss_kib'] for x in runs)}
    returned=work/'returned.npz';return_npz(source,finals['native'],returned)
    ref=PretoriusRecurrentSubstrate.load(finals['python']);actual=PretoriusRecurrentSubstrate.load(returned);assert ref.tick==actual.tick==160
    errors=compare_arrays(actual,ref)
    return {'status':'host_resource_component_pass','arms':arms,'final_max_abs':errors,'tick':actual.tick,'probe_executable_bytes':exe.stat().st_size,'compiler':subprocess.check_output([compiler,'--version'],text=True).splitlines()[0],'flags':FLAGS,'platform':platform.platform(),'cpu':next(x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'python':sys.version,'numpy':np.__version__,'thread_env':env['OPENBLAS_NUM_THREADS']}

if __name__=='__main__':
    if len(sys.argv)==4 and sys.argv[1]=='--worker':worker(Path(sys.argv[2]),Path(sys.argv[3]))
    else:
        with tempfile.TemporaryDirectory(prefix='minimus-resource-') as tmp:print(json.dumps(run(Path(tmp)),indent=2))
