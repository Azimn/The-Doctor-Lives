"""RT-N07: matched resource measurement using the real RT-N06 cartridge."""
import argparse, hashlib, json, os, pathlib, re, shutil, sqlite3, statistics, subprocess
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(a):
    assert __debug__;a.out.mkdir();env=dict(os.environ,PATH='/nonexistent')
    original=sha(a.db);records=[]
    for i in range(6):
        # Alternate order to reduce systematic first-run cache effects.
        order=('before','after') if i%2==0 else ('after','before')
        pair={}
        for arm in order:
            exe=getattr(a,arm);db=a.out/f'{i}-{arm}.sqlite3';shutil.copyfile(a.db,db)
            usage=a.out/f'{i}-{arm}.time'
            cmd=['/usr/bin/time','-f','%M %e','-o',str(usage),str(exe),'hear-ack',str(db),'ascii']
            result=subprocess.run(cmd,env=env,capture_output=True,check=True,timeout=60)
            receipt=json.loads(result.stdout);rss,wall=usage.read_text().split()
            checkpoint=subprocess.check_output([str(exe),'export',str(db)],env=env)
            with sqlite3.connect(db) as conn:
                memory=conn.execute("SELECT text,kind,evidence_class,external,confidence,base_salience,tags_json FROM memories WHERE source='local-emission:ascii'").fetchall()
                needs=conn.execute('SELECT * FROM needs ORDER BY key').fetchall()
                history=conn.execute("SELECT value FROM meta WHERE key='ipseity:tower-history-head:v1'").fetchone()
                assert len(memory)==1 and json.loads(history[0])['sequence']==8
                assert conn.execute('PRAGMA integrity_check').fetchone()==('ok',)
            pair[arm]=dict(rss_kib=int(rss),wall_seconds=float(wall),checkpoint_sha256=hashlib.sha256(checkpoint).hexdigest(),waking_tick=receipt['waking_tick'],neural_tick=receipt['neural_tick'],memory=memory,needs=needs,db_bytes=db.stat().st_size)
            assert receipt['checkpoint_sha256']==pair[arm]['checkpoint_sha256'] and not receipt['replayed']
        # Exact neural bytes, experience values and needs; IDs and audit wall
        # time are generated afresh. Full original differential is RT-N06.
        for k in ('checkpoint_sha256','waking_tick','neural_tick','memory','needs'):
            assert pair['before'][k]==pair['after'][k],(i,k)
        records.append(pair)
    assert sha(a.db)==original
    closure={}
    output=subprocess.check_output(['ldd',str(a.after)],text=True)
    for line in output.splitlines():
        match=re.search(r'=>\s+(/\S+)\s+\(',line) or re.match(r'\s*(/\S+)\s+\(',line)
        if match:
            p=pathlib.Path(match.group(1)).resolve()
            closure[str(p)]=p.stat().st_size
    assert not any(re.search(r'lib(pcre2|crypto|ssl|python)',p) for p in closure)
    summary={}
    for arm in ('before','after'):
        rows=[r[arm] for r in records]
        summary[arm]=dict(peak_rss_kib=max(v['rss_kib'] for v in rows),
                          median_rss_kib=statistics.median(v['rss_kib'] for v in rows),
                          wall_seconds=[v['wall_seconds'] for v in rows],
                          executable_bytes=getattr(a,arm).stat().st_size,cartridge_bytes=rows[-1]['db_bytes'])
    report=dict(status='pass',scope='matched_actual_acquisition_resource_measurement',pairs=records,summary=summary,
                input_cartridge_bytes=a.db.stat().st_size,linked_file_bytes=closure,
                linked_file_total_bytes=sum(closure.values()))
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(pairs=len(records),**summary,input_cartridge_bytes=report['input_cartridge_bytes'],
                          linked_file_total_bytes=report['linked_file_total_bytes'],linked_file_bytes=closure)))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('before','after','db','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
    a=p.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
