import pathlib, tempfile, subprocess, sys
D=pathlib.Path(__file__).resolve().parent
a,b,t=map(pathlib.Path,sys.argv[1:4])
lines=t.read_text().splitlines()
def run(lines,expect):
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/'trace.tsv';p.write_text('\n'.join(lines)+'\n')
        c=subprocess.run([sys.executable,str(D/'verify-rank.py'),str(a),str(b),str(p)],capture_output=True)
        assert (c.returncode==0)==expect,c.stderr.decode()
run(lines,True)
for label, mut in [
 ("missing pool row",lambda a:a[:-1]),
 ("duplicate pool row",lambda a:a+[a[-1]]),
 ("forged digest",lambda a:[x.replace(x.split('\t')[2],'0'*64) if x.startswith(('P4RANK\t','P4POOL\t')) else x for x in a]),
 ("explicit trace failure",lambda a:a+['P4RANK_ERROR test'])]:
    run(mut(lines),False); print('PASS',label)
