"""PH-P01 matched standalone comparison; disposable state only."""
import argparse, hashlib, json, resource, statistics, time, tempfile
from pathlib import Path
from phantasmagorium import OrganStore, IntegrityError
from phantasmagorium.store import canonical
from ph_persistence import DeltaStore
from ph_scratch import ScratchStore
from ph_compact import CompactStore
from demo import SCENE


def logical(store):
    with store.connection() as con:
        rows = {t: con.execute('SELECT * FROM '+t+' ORDER BY '+k).fetchall()
                for t,k in [('meta','key'),('events','seq'),('files','path')]}
    size = sum(len(r[1]) for r in rows['files'])
    rows['files'] = [(path, hashlib.sha256(blob).hexdigest(), sha, len(blob))
                     for path,blob,sha in rows['files']]
    assert all(a == b for _,a,b,_ in rows['files'])
    return hashlib.sha256(canonical(rows).encode()).hexdigest(), size, len(rows['files'])


def run(mode, nights):
    cls = {'delta': DeltaStore, 'scratch': ScratchStore, 'compact': CompactStore, 'raw': OrganStore}[mode]
    t0 = time.perf_counter(); cpu0 = time.process_time()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); t=time.perf_counter(); store=cls(root, character_id='pretorius_review'); startup=(time.perf_counter()-t)*1000
        times={k:[] for k in ('imagine','night','recollect','tick')}; reopens=[]; nightmares=0; chain=[]; compactions=[]
        metrics=dict(restored_bytes=0,restored_files=0,written_bytes=0,written_rows=0,deleted_rows=0)
        _, prev_bytes, prev_count=logical(store)
        for day in range(nights):
            for op, kwargs in [('imagine',dict(scene_request=SCENE,seed=1200+day,mode='mixed')),('night',dict(day=day,seed=5000+day)),('recollect',dict(seed=9000+day)),('tick',dict(quiet=True,steps=8))]:
                t=time.perf_counter(); v=store.apply(op,request_id=f'{op}-{day}',**kwargs); times[op].append((time.perf_counter()-t)*1000)
                if op=='night':nightmares+=v['nightmare']
                state,size,count=logical(store)
                chain.append([hashlib.sha256(canonical(v).encode()).hexdigest(),state])
                if mode=='raw':
                    metrics['restored_bytes']+=prev_bytes;metrics['restored_files']+=prev_count
                    metrics['written_bytes']+=size;metrics['written_rows']+=count;metrics['deleted_rows']+=prev_count
                prev_bytes,prev_count=size,count
            if day%10==9:
                t=time.perf_counter()
                if mode!='raw':
                    for k in metrics:metrics[k]+=store.metrics[k]
                    if mode=='compact':
                        store.finish();compactions.extend(store.compactions)
                    else:store.close()
                store=cls(root,character_id='pretorius_review');assert logical(store)[0]==chain[-1][1]
                reopens.append((time.perf_counter()-t)*1000)
        if mode!='raw':
            for k in metrics:metrics[k]+=store.metrics[k]
            if mode=='compact':
                store.finish();compactions.extend(store.compactions)
            else:store.close()
        wall=(time.perf_counter()-t0)*1000;cpu=(time.process_time()-cpu0)*1000
        assert store.verify()['sqlite']=='ok'
        files=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
        return dict(mode=mode,nights=nights,nightmares=nightmares,chain=chain,compactions=compactions,startup_ms=startup,reopen_ms=reopens,elapsed_ms=wall,cpu_ms=cpu,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,db_bytes=files,logical_bytes=prev_bytes,logical_files=prev_count,metrics=metrics,timing={k:dict(median=statistics.median(v),p95=sorted(v)[max(0,(95*len(v)+99)//100-1)]) for k,v in times.items()})


def controls(cls=DeltaStore):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        a=OrganStore(root/'a',character_id='pretorius_review'); b=cls(root/'b',character_id='pretorius_review')
        def pair(op,req,**kw):
            x=a.apply(op,request_id=req,**kw);y=b.apply(op,request_id=req,**kw)
            assert canonical(x)==canonical(y) and logical(a)==logical(b),op
            return x
        pair('imagine','f',scene_request=SCENE,seed=123,mode='mixed');old=logical(b)
        pair('imagine','f',scene_request=SCENE,seed=123,mode='mixed');assert logical(b)==old
        try:b.apply('imagine',request_id='f',scene_request=SCENE,seed=124,mode='mixed')
        except IntegrityError:pass
        else:raise AssertionError('conflicting retry')
        assert logical(b)==old
        pair('tick','warm',quiet=True,steps=1)
        scratch=Path(b._cache.name); (scratch/'foreign.json').write_text('{}'); (scratch/'organ_checkpoint.json').write_text('{}')
        pair('tick','repair',quiet=True,steps=1);assert not (scratch/'foreign.json').exists()
        before=logical(b)
        def fail(organ,state):
            organ.tick(quiet=True,steps=3);raise RuntimeError('injected')
        try:b.transact(fail)
        except RuntimeError:pass
        else:raise AssertionError('failed transaction')
        assert logical(b)==before and b._cache is None
        pair('tick','recover',quiet=True,steps=1)
        a2=OrganStore(root/'a',character_id='pretorius_review');b2=OrganStore(root/'b',character_id='pretorius_review')
        assert a2.apply('tick',request_id='cross',quiet=True,steps=2)==b2.apply('tick',request_id='cross',quiet=True,steps=2)
        pair('tick','sync',quiet=True,steps=1)
        for i in range(9):pair('tick',f'expire{i}',quiet=True,steps=8)
        v=pair('imagine','f',scene_request=SCENE,seed=123,mode='mixed');assert v.get('expired') is True
        b.close();b=cls(root/'b',character_id='pretorius_review');assert logical(a)==logical(b)
        pair('night','night',day=1,seed=42)
        assert b.backup(root/'backup.sqlite3')['integrity']=='ok'
        with b.connection() as con:con.execute("UPDATE files SET content=? WHERE path='organ_checkpoint.json'",(b'{}',))
        try:b.apply('tick',request_id='tamper',quiet=True,steps=1)
        except IntegrityError:pass
        else:raise AssertionError('tamper accepted')
        assert b._cache is None
        b.close()
    return ['exact_retry','conflicting_retry','cache_repair_and_stale_file','rollback_and_discard','cross_instance_writer','expiry_redaction','cold_restart','backup_integrity','tampered_blob_rejected']

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['raw','delta','scratch','compact','controls','scratch-controls']);p.add_argument('--nights',type=int,default=30);a=p.parse_args();print(json.dumps(controls(ScratchStore if a.mode=='scratch-controls' else DeltaStore) if a.mode.endswith('controls') else run(a.mode,a.nights)))
