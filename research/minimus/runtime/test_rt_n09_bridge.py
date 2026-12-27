"""Read-only RT-N09 no-query policy scoring differential, pinned oracle."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
from unittest.mock import patch
import sys
import numpy as np
from test_rt_n06 import PINS, blob, sha, frozen_copy
from test_rt_n08 import full_state

def run(a):
    assert __debug__
    for name, digest in PINS.items():
        assert blob((a.root/'doctor_lives'/name).read_bytes()) == digest
    sys.path.insert(0, str(a.root))
    from doctor_lives.cognition import PretoriusBrain
    from doctor_lives.tower_ipseity import TowerIpseity
    from doctor_lives.phenomenology import PhenomenalMode, SubjectiveSourceKind
    from doctor_lives.history import spreading_activation
    a.out.mkdir()
    env=dict(os.environ, PATH='/nonexistent')
    checks=[]; pairs=[]; resources=[]
    def call(*args, code=0, measure=None, fault=None):
        cmd=[str(a.exe.with_name('minimus-lifecycle-fault') if fault else a.exe), *map(str,args)]
        e=dict(env)
        if fault:e['MINIMUS_RT_FAULT']=fault
        if measure: cmd=['/usr/bin/time','-f','%M %e','-o',str(measure),*cmd]
        p=subprocess.run(cmd,env=e,capture_output=True,timeout=60)
        assert p.returncode==code,(args,p.returncode,p.stderr.decode(errors='replace'))
        if measure:
            rss,wall=measure.read_text().split()
            resources.append(dict(case=measure.stem,peak_rss_kib=int(rss),wall_seconds=float(wall)))
        return json.loads(p.stdout) if not code else None
    def check(name,ok):
        assert ok,name
        checks.append(name)
    def compare(x,y,path,errors):
        if isinstance(y,dict):
            assert set(x)==set(y),(path,set(x)^set(y))
            for k,v in y.items():compare(x[k],v,path+'.'+k,errors)
        elif isinstance(y,list):
            assert isinstance(x,list) and len(x)==len(y),(path,len(x),len(y))
            for i,v in enumerate(y):compare(x[i],v,path+'.'+str(i),errors)
        elif isinstance(y,float):
            err=abs(x-y);errors[path]=err
            assert np.isclose(x,y,atol=2e-6,rtol=2e-5),(path,x,y,err)
        else:assert x==y,(path,x,y)
    def compare_retrieval(actual,direct,ranked):
        for key,rows in [('direct_memory_scores',direct),('ranked_memory_scores',ranked)]:
            observed=actual[key]
            assert [x[0] for x in observed]==[row['id'] for _,row in rows],key
            for (mid,score),(expected,row) in zip(observed,rows):
                assert abs(score-expected)<=2e-15,(key,mid,score,expected)
        return True
    pack=a.rt06/'founder.minp'
    due="INSERT INTO commitments(id,created_tick,updated_tick,description,status,due_tick,importance,source) VALUES('fixture-due',1,1,'I intend to read.','overdue',1,.7,'fixture')"
    concern="INSERT INTO concerns(id,created_tick,updated_tick,description,status,importance,uncertainty,source) VALUES('fixture-concern',1,1,'I consider authority and danger.','open',.8,.5,'fixture')"
    def setup(name,statements):
        d=a.out/('ref-'+name);shutil.copytree(a.rt06/'founder',d)
        ref=PretoriusBrain(d)
        with sqlite3.connect(d/'brain.sqlite3') as db:
            for sql in statements:db.execute(sql)
            if name.endswith('owned-graph'):
                db.execute("INSERT INTO commitments(id,created_tick,updated_tick,description,status,due_tick,importance,source) VALUES('owned-lab',1,1,'read the book','overdue',1,.9,'telos:native:fixture-policy')")
        if name.endswith('owned-graph'):
            subject=TowerIpseity(ref)
            event=subject.event('Telos','I still intend to read the book.',PhenomenalMode.INTENTION,('owned-lab','fixture-policy'),attribution=SubjectiveSourceKind.SELF_OBSERVED)
            with ref.store.transaction() as db:subject.record(db,'laboratory-intention:owned-lab',(event,),phase='intention')
            direct,_=ref._ranked_memory_sets(48,audit=False)
            ids=[row['id'] for _,row in direct[:5]]
            assert len(ids)==5
            with sqlite3.connect(d/'brain.sqlite3') as db:
                for i,mid in enumerate(ids):
                    db.execute("INSERT INTO history_nodes VALUES(?,?,?,?,?,?)",('zz-rt10-'+str(i),'fixture','memory',0.,mid,'{}'))
                for i,j,weight in ((0,1,.8),(1,2,.7),(0,3,-.9),(3,4,-.8),(1,4,.6),(0,1,.9)):
                    eid='rt10-edge-'+str(i)+'-'+str(j)+'-'+str(weight)
                    db.execute("INSERT INTO history_edges VALUES(?,?,?,?,?,?)",(eid,'zz-rt10-'+str(i),'zz-rt10-'+str(j),weight,'fixture','{}'))
        frozen=a.out/(name+'-frozen.sqlite3');frozen_copy(d/'brain.sqlite3',frozen)
        native=a.out/(name+'.sqlite3');call('init',native,frozen,pack,sha(pack.read_bytes()))
        return ref,native
    for name,sql in [('due',[due]),('concern',[concern]),('both',[due,concern]),('empty',[due,'UPDATE memories SET active=0']),('owned-graph',[concern])]:
        ref,native=setup(name,sql)
        before=sha(native.read_bytes());logical=full_state(native)
        nt=ref.neural.tick
        direct,ranked=ref._ranked_memory_sets(48,audit=False)
        owned=TowerIpseity(ref).owned_events()
        bonuses,_=spreading_activation(ref.store,[row['id'] for _,row in direct[:3]])
        expected=ref.think('heartbeat')
        with sqlite3.connect(ref.store.path) as db:
            candidate_ids=json.loads(db.execute('SELECT candidate_record_ids_json FROM policy_decisions WHERE id=?',(expected['policy_decision_id'],)).fetchone()[0])
        actual=call('policy-bridge',native,measure=a.out/(name+'-resource.txt'))
        errors={}
        for key in ('base_action_scores','action_scores','state_pressure','selected_action'):
            compare(actual[key],expected[key],key,errors)
        check(name+' full scoring audit and tendency',True)
        check(name+' exact owned intentions',actual['owned_intention_ids']==sorted(rid for rid,_ in owned))
        check(name+' exact signed activation ids',actual['activated_memory_ids']==sorted(bonuses))
        check(name+' ordered retrieval scores at 2e-15 absolute',compare_retrieval(actual,direct,ranked))
        check(name+' exact post-spreading rank',actual['ranked_memory_ids']==[row['id'] for _,row in ranked])
        check(name+' exact policy candidates and selected memories',actual['candidate_record_ids']==candidate_ids and actual['selected_record_ids']==expected['source_record_ids'])
        check(name+' immutable cartridge and oracle neural tick',sha(native.read_bytes())==before and full_state(native)==logical and ref.neural.tick==nt)
        check(name+' deterministic replay',call('policy-bridge',native)==actual)
        if name=='empty':check('empty direct retrieval',actual['state_pressure']['history_retrieval_ids']==[])
        pairs.append(dict(case=name,selected=actual['selected_action'],errors=errors))
    _,native=setup('quiet',[])
    before=sha(native.read_bytes());logical=full_state(native)
    call('policy-bridge',native,code=2)
    check('quiet trigger refused without mutation',sha(native.read_bytes())==before and full_state(native)==logical)
    _,native=setup('tamper',[due])
    with sqlite3.connect(native) as db:
        db.execute("UPDATE meta SET value=value||' ' WHERE key LIKE 'ipseity:tower-history:%'")
    before=sha(native.read_bytes());logical=full_state(native)
    call('policy-bridge',native,code=2)
    check('tampered source refused without mutation',sha(native.read_bytes())==before and full_state(native)==logical)
    # RT-N11: actual waking tick on an independently opened native
    # cartridge, compared with original heartbeat including its thought.
    from doctor_lives import cognition as original_cognition, history as original_history
    from doctor_lives.tower_ipseity import verify_subject_history
    from test_rt_n06 import table
    for name,sql in [('live-due',[due]),('live-concern',[concern]),('live-empty',[due,'UPDATE memories SET active=0']),('live-owned-graph',[concern])]:
        ref,native=setup(name,sql)
        initial=call('inspect',native);pre_neural=initial['checkpoint_sha256'];start=initial['waking_tick']
        result=call('think-tick',native,'first',start)
        assert not result['replayed'] and result['waking_tick']==start+1
        ids={'policy':result['policy_id'],'thought':result['thought_id']}
        with patch.object(original_cognition,'new_id',lambda prefix:ids[prefix]),patch.object(original_history,'new_id',lambda prefix:result['retrieval_id']):
            expected=ref.heartbeat(1)
        assert len(expected['thoughts'])==1
        thought=expected['thoughts'][0]
        with sqlite3.connect(native) as db,sqlite3.connect(ref.store.path) as oracle:
            db.row_factory=oracle.row_factory=sqlite3.Row
            policy=dict(db.execute('SELECT * FROM policy_decisions WHERE id=?',(result['policy_id'],)).fetchone())
            native_thought=dict(db.execute('SELECT * FROM thoughts WHERE id=?',(result['thought_id'],)).fetchone())
            check(name+' native thought and selected memories',native_thought['text']==thought['text'] and json.loads(native_thought['source_record_ids_json'])==thought['source_record_ids'] and policy['selected_action']==thought['selected_action'])
            errs={}
            for key in ('base_action_scores','action_scores','state_pressure'):compare(json.loads(policy[key+'_json']),thought[key],name+'.'+key,errs)
            check(name+' actual native policy audit',policy['neural_checkpoint_sha256']==pre_neural and policy['policy_version']==thought['policy_version'])
            ra=dict(db.execute('SELECT * FROM retrieval_audits WHERE id=?',(result['retrieval_id'],)).fetchone());oa=dict(oracle.execute('SELECT * FROM retrieval_audits WHERE id=?',(result['retrieval_id'],)).fetchone())
            for key in ('config_json','direct_memory_ids_json','activated_memory_ids_json','path_contributions_json','ranked_memory_ids_json'):
                compare(json.loads(ra[key]),json.loads(oa[key]),name+'.'+key,errs)
            check(name+' exact native retrieval source paths and configuration',ra['state_digest_before']==ra['state_digest_after'])
            check(name+' exact owned history',verify_subject_history(db)==verify_subject_history(oracle))
            for sql0 in ('SELECT id,rehearsal_count,last_rehearsed_tick,updated_tick FROM memories ORDER BY id','SELECT * FROM needs ORDER BY key','SELECT * FROM commitments ORDER BY id'):
                assert [tuple(x) for x in db.execute(sql0)]==[tuple(x) for x in oracle.execute(sql0)],(name,sql0)
            check(name+' exact rehearsal and needs and intentions',True)
        after=call('inspect',native)
        check(name+' no neural step and one thought history',after['neural_tick']==initial['neural_tick'] and after['checkpoint_sha256']==pre_neural and after['state_revision']==initial['state_revision']+3 and after['structural_history_entries']==initial['structural_history_entries']+1)
        before=full_state(native);again=call('think-tick',native,'first',start)
        check(name+' cold thought retry immutable',again['replayed'] and full_state(native)==before)
    for fault in ('think-tick-clock','think-tick-thought','think-tick-before-commit','think-tick-after-commit'):
        _,native=setup(fault,[due]);start=call('inspect',native)['waking_tick'];before=full_state(native)
        call('think-tick',native,'fault',start,code=91,fault=fault)
        call('inspect',native)
        if fault!='think-tick-after-commit':check(fault+' rollback',full_state(native)==before)
        result=call('think-tick',native,'fault',start)
        check(fault+' exact retry',result['replayed']==(fault=='think-tick-after-commit') and call('inspect',native)['waking_tick']==start+1)
    _,native=setup('quiet-think',[])
    start=call('inspect',native)['waking_tick'];before=full_state(native)
    call('think-tick',native,'quiet',start,code=2)
    check('no thought on quiet tick',full_state(native)==before)
    # RT-N12: a single native command autonomously crosses from quiet
    # waking into an overdue commitment and two successive deliberations.
    ref,native=setup('mixed-run',[due.replace("'overdue',1","'open',11")])
    start=call('inspect',native)['waking_tick']
    assert start==9
    result=call('live-run',native,'life',start,4)
    check('native scheduler quiet-to-thought transition',result['quiet_ticks']==2 and result['deliberative_ticks']==2)
    from test_rt_n06 import table
    ids=table(native,"SELECT id FROM thoughts WHERE trigger='heartbeat' ORDER BY tick")
    policies=table(native,"SELECT id FROM policy_decisions WHERE trigger='heartbeat' ORDER BY tick")
    audits=table(native,"SELECT id FROM retrieval_audits WHERE query='' ORDER BY tick")
    assert len(ids)==len(policies)==len(audits)==2
    it={'policy':iter(x[0] for x in policies),'thought':iter(x[0] for x in ids)}
    ai=iter(x[0] for x in audits)
    with patch.object(original_cognition,'new_id',lambda prefix:next(it[prefix])),patch.object(original_history,'new_id',lambda prefix:next(ai)):
        expected=ref.heartbeat(4)
    check('native scheduler original two thoughts',len(expected['thoughts'])==2)
    with sqlite3.connect(native) as db,sqlite3.connect(ref.store.path) as oracle:
        db.row_factory=oracle.row_factory=sqlite3.Row
        check('mixed native lifecycle exact owned history',verify_subject_history(db)==verify_subject_history(oracle))
        for sql0 in ('SELECT id,rehearsal_count,last_rehearsed_tick,updated_tick FROM memories ORDER BY id','SELECT * FROM needs ORDER BY key','SELECT * FROM commitments ORDER BY id'):
            assert [tuple(x) for x in db.execute(sql0)]==[tuple(x) for x in oracle.execute(sql0)],sql0
    check('mixed native lifecycle exact evolving rehearsal and physiology',True)
    before=full_state(native)
    check('mixed native lifecycle exact retry',call('live-run',native,'life',start,4)==result and full_state(native)==before)
    _,native=setup('mixed-fault',[due.replace("'overdue',1","'open',11")])
    start=call('inspect',native)['waking_tick']
    call('live-run',native,'life',start,4,code=91,fault='think-tick-before-commit')
    check('mixed native lifecycle preserves quiet prefix on thought crash',call('inspect',native)['waking_tick']==start+2)
    result=call('live-run',native,'life',start,4)
    check('mixed native lifecycle resumes across thought crash',result['quiet_ticks']==2 and result['deliberative_ticks']==2 and call('inspect',native)['waking_tick']==start+4)
    # RT-N13: controlled Tower provenance fixtures, not world execution.
    def tower_fixture(prospective,invalid):
        pid='tower-fixture-policy';cid='tower-fixture-commitment';desc='read the book'
        source='telos:native:tower'+('-prospective' if prospective else '')+':'+pid
        candidate=dict(target='book',room='study',prior_policy_id='prior-policy',prior_memory_id='prior-memory')
        goal=dict(candidate,origin_policy_id=pid,description=desc)
        if invalid=='goal':goal['room']='elsewhere'
        pressure=json.dumps(dict(prospective_goals=dict(candidates={'read':candidate})))
        def quote(s):return "'"+s.replace("'","''")+"'"
        sql=[f"INSERT INTO commitments(id,created_tick,updated_tick,description,status,due_tick,importance,source) VALUES('{cid}',1,1,'{desc}','overdue',1,.9,'{source}')"]
        if invalid=='missing':return sql
        sql.append(f"INSERT INTO policy_decisions(id,tick,created_at,trigger,selected_action,base_action_scores_json,state_pressure_json,action_scores_json,candidate_record_ids_json,selected_record_ids_json,neural_tick,neural_checkpoint_sha256,policy_version) VALUES('{pid}',1,'2026-01-01T00:00:00+00:00','noesis_world_affordance','read','{{}}',{quote(pressure)},'{{}}','[]','[]',0,'fixture','fixture')")
        text='I intend to '+('read the chair' if invalid=='motor' else desc)+'.'
        sql.append(f"INSERT INTO thoughts(id,tick,text,trigger,generated_by,source_record_ids_json,action_tendencies_json) VALUES('tower-fixture-thought',1,{quote(text)},'fixture','noesis_world_affordance:{pid}','[]','{{}}')")
        if prospective:
            if invalid!='missing-goal':sql.append(f"INSERT INTO meta(key,value) VALUES('telos:tower-prospective:{cid}',{quote(json.dumps(goal))})")
            origin='I intend to '+('read the chair' if invalid=='origin' else desc)+'.'
            sql.append(f"INSERT INTO thoughts(id,tick,text,trigger,generated_by,source_record_ids_json,action_tendencies_json) VALUES('tower-origin',1,{quote(origin)},'fixture','ipseity_prospective:{pid}','[]','{{}}')")
        return sql
    for name,prospective,invalid in [('tower-motor',False,None),('tower-prospective',True,None),('tower-unowned',False,'missing'),('tower-bad-motor',False,'motor'),('tower-bad-goal',True,'goal'),('tower-no-goal',True,'missing-goal'),('tower-bad-origin',True,'origin')]:
        ref,native=setup(name,tower_fixture(prospective,invalid));before=full_state(native)
        try:
            owned=TowerIpseity(ref).owned_events()
        except PermissionError:
            assert invalid not in (None,'missing')
            call('policy-bridge',native,code=2)
            start=call('inspect',native)['waking_tick']
            call('live-run',native,'invalid',start,1,code=2)
            check(name+' invalid origin refuses preview and live tick atomically',full_state(native)==before)
            continue
        assert invalid in (None,'missing')
        direct,ranked=ref._ranked_memory_sets(48,audit=False)
        actual=call('policy-bridge',native)
        check(name+' exact original owned IDs',actual['owned_intention_ids']==sorted(rid for rid,_ in owned))
        check(name+' exact original direct and activated ranking',actual['state_pressure']['history_retrieval_ids']==[row['id'] for _,row in direct] and actual['ranked_memory_ids']==[row['id'] for _,row in ranked])
        check(name+' preview immutability',full_state(native)==before)
        start=call('inspect',native)['waking_tick'];result=call('think-tick',native,'tower',start)
        ids={'policy':result['policy_id'],'thought':result['thought_id']}
        with patch.object(original_cognition,'new_id',lambda prefix:ids[prefix]),patch.object(original_history,'new_id',lambda prefix:result['retrieval_id']):
            expected=ref.heartbeat(1)
        assert len(expected['thoughts'])==1
        with sqlite3.connect(native) as db,sqlite3.connect(ref.store.path) as oracle:
            db.row_factory=oracle.row_factory=sqlite3.Row
            check(name+' exact original owned thought history',verify_subject_history(db)==verify_subject_history(oracle))
            for sql0 in ('SELECT id,rehearsal_count,last_rehearsed_tick,updated_tick FROM memories ORDER BY id','SELECT * FROM commitments ORDER BY id'):
                assert [tuple(x) for x in db.execute(sql0)]==[tuple(x) for x in oracle.execute(sql0)],(name,sql0)
        check(name+' original rehearsal and intention continuity',True)
    # Independent audit regression: absolute tick 2^60 with nearby ages.
    # The legacy RT-N06 oracle remains pinned; this does NOT qualify the
    # newer certified typed-owned-memory boundary.
    tick=2**60
    sql=[due,"UPDATE meta SET value='%d' WHERE key='tick'"%tick,
         "UPDATE memories SET active=0",
         "UPDATE memories SET active=1,created_tick=%d,updated_tick=%d,rehearsal_count=0,last_rehearsed_tick=NULL,base_salience=.4,confidence=.8,tags_json='[]' WHERE rowid=(SELECT min(rowid) FROM memories)"%(tick-24,tick-1),
         "UPDATE memories SET active=1,created_tick=%d,updated_tick=%d,rehearsal_count=0,last_rehearsed_tick=NULL,base_salience=.4,confidence=.8,tags_json='[]' WHERE rowid=(SELECT min(rowid) FROM memories WHERE rowid>(SELECT min(rowid) FROM memories))"%(tick-24,tick-2),
         "UPDATE memories SET active=1,kind='dream_recollection',evidence_class='dreamed_not_lived',created_tick=%d,updated_tick=%d,rehearsal_count=2,last_rehearsed_tick=%d,base_salience=.4,confidence=.8,tags_json='[]' WHERE rowid=(SELECT max(rowid) FROM memories)"%(tick-32,tick-16,tick-16)]
    ref,native=setup('large-tick-age',sql)
    direct,ranked=ref._ranked_memory_sets(48,audit=False)
    assert len(direct)==3 and len(ranked)==3
    before=full_state(native);actual=call('policy-bridge',native)
    check('large-tick integer age and dream accessibility exact scores',compare_retrieval(actual,direct,ranked))
    check('large-tick preview immutable',full_state(native)==before)
    # Certified typed declarations must not silently enter the legacy
    # runtime. This is a refusal guard, not a typed ownership implementation.
    for suffix,key in [('plane','ipseity:memory-plane:v1:fixture'),('preawakening','ipseity:preawakening-admissions:v1')]:
        source=a.out/('unsupported-'+suffix+'.sqlite3')
        frozen_copy(a.rt06/'founder'/'brain.sqlite3',source)
        with sqlite3.connect(source) as db:
            db.execute('INSERT INTO meta(key,value) VALUES(?,?)',(key,'{"plane":"evidence"}'))
        dest=a.out/('unsupported-'+suffix+'-native.sqlite3');before=sha(source.read_bytes())
        call('init',dest,source,pack,sha(pack.read_bytes()),code=2)
        check('certified '+suffix+' boundary fails closed before publication',not dest.exists() and sha(source.read_bytes())==before)
    # P99-inspired scratch scaling: a disk-backed exact graph search, not
    # approximate LSH or a reduced memory responsibility. 1300 records plus
    # a signed star graph exercise retrieval beyond its 48-result window.
    archive_sql=[due,
      """WITH RECURSIVE seq(i) AS (VALUES(0) UNION ALL SELECT i+1 FROM seq WHERE i<1299)
      INSERT INTO memories(id,created_tick,updated_tick,kind,text,source,evidence_class,external,confidence,authored,base_salience,tags_json)
      SELECT printf('archive-fixture-%04d',i),9,9,'observation','I see a book in the study.','fixture:archive','lived_runtime_memory',0,.8,0,CASE WHEN i=0 THEN .98 ELSE .90 END,'[]' FROM seq""",
      """INSERT INTO history_nodes(node_id,label,node_type,activation,memory_id,provenance_json)
      SELECT 'node-'||id,'archive fixture','memory',0.,id,'{}' FROM memories WHERE id LIKE 'archive-fixture-%'""",
      """INSERT INTO history_edges(edge_id,source_node_id,target_node_id,weight,kind,provenance_json)
      SELECT 'edge-'||id,'node-archive-fixture-0000','node-'||id,CASE WHEN substr(id,-1) IN ('0','3','6','9') THEN -.4 ELSE .6 END,'fixture','{}' FROM memories WHERE id LIKE 'archive-fixture-%' AND id<>'archive-fixture-0000'"""]
    ref,native=setup('archive-1300',archive_sql)
    direct,ranked=ref._ranked_memory_sets(48,audit=False)
    assert len(direct)==len(ranked)==48
    before=full_state(native);actual=call('policy-bridge',native,measure=a.out/'archive-1300-resource.txt')
    check('1300-record exact bounded direct and activated result',compare_retrieval(actual,direct,ranked))
    check('1300-record archive traversal preserves entire state',full_state(native)==before)
    check('1300-record archive deterministic replay',actual==call('policy-bridge',native))
    fields={}
    for pair in pairs:
        for k,v in pair['errors'].items():fields[k]=max(fields.get(k,0.),v)
    report=dict(status='pass',scope='no_query_policy_scoring_and_native_waking_thought',pairs=pairs,checks=checks,resources=resources,executable_bytes=a.exe.stat().st_size,peak_rss_kib=max(x['peak_rss_kib'] for x in resources),max_field_errors=fields)
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    groups={k:max((v for f,v in fields.items() if f.startswith(k+'.')),default=0.) for k in ('base_action_scores','action_scores','state_pressure')}
    print(json.dumps(dict(matched_pairs=len(pairs),checks=len(checks),max_errors=groups,peak_rss_kib=report['peak_rss_kib'],executable_bytes=report['executable_bytes'],resources=resources)))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('exe','root','rt06','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
