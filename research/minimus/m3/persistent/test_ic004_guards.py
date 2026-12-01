"""Controlled guards, plus actual receipt tests on a disposable finished H snapshot."""
import argparse, contextlib, copy, hashlib, json, math, pathlib, shutil, sqlite3, sys, tempfile
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
import activation_v2 as a

def run(root,final):
    sys.path.insert(0,str(root))
    from doctor_lives import tower_prospective as tp,tower_ipseity as ti,mnemosyne_pilot as mp,dream_resurfacing as dr
    from doctor_lives.small_tower import SmallTowerSource
    from doctor_lives.store import BrainStore
    passed=[]
    def check(label,x):assert x,label;passed.append(label)
    graph={'garden':{'kitchen'},'kitchen':{'garden','library'},'library':{'kitchen'}}
    check('original multi-hop route',tp.first_step(graph,'garden','library')=='move_kitchen')
    check('no known route',tp.first_step(graph,'garden','laboratory') is None)
    check('same room no journey',tp.first_step(graph,'garden','garden') is None)
    check('deterministic route tie',tp.first_step({'a':{'c','b'},'b':{'z'},'c':{'z'}},'a','z')=='move_b')
    check('bounded acquisition',a.acquisition_pressure({'appraisal':1.})==.02)
    for value in [0.,-1.,1.1,float('nan')]:
        try:a.acquisition_pressure({'appraisal':value})
        except ValueError:passed.append('invalid acquisition '+str(value))
        else:raise AssertionError('invalid acquisition accepted')
    check('body deferral preserved',tp.deferred_need('eat','I am at ease.',None,None,'garden',set())=='appetite_satisfied')
    check('blocked activity preserved',tp.unavailable_activity('read','library','library',set(),{})=='currently_unavailable')
    check('urgent activities unhabituated',not a.DISCRETIONARY.intersection({'sleep','rest','eat','cook','draw_water','gather_fuel'}))
    def ep(action='walk',room='garden',peer=False,**kw):return dict(action=action,room=room,peer=peer,**kw)
    check('intervening receipt decay',sum(w for _,w in a.load_evidence([ep(),ep('eat'),ep()],'walk','garden',False))==1+.75**2)
    check('wrong room no habituation',a.load_evidence([ep(room='library')],'walk','garden',False)==[])
    check('different peer no habituation',a.load_evidence([ep('converse',peer=False)],'converse','garden',True)==[])
    with tempfile.TemporaryDirectory() as tmp:
        tmp=pathlib.Path(tmp);shutil.copytree(final,tmp/'actual');store=BrainStore(tmp/'actual/state/brain.sqlite3');brain=NS(store=store);provider=SmallTowerSource(root/'pinned-tower',tmp/'actual/world.json');episodes=a.completed(brain,provider)
        check('actual distinct physical completions',len(episodes)>1 and len({e['seq'] for e in episodes})==len(episodes))
        prior=episodes[-1];check('targeted lookup retrieves older real receipt',a.completed(brain,provider,policies={prior['pid']})==[prior] and prior not in a.completed(brain,provider,limit=1))
        # Force 65 newer *unverified* index rows into a disposable DB, never accepted as physical experience.
        # No actual-world history or original receipt is edited. This tests the old LIMIT 64 failure mode.
        with store.transaction() as db:
            p=db.execute('SELECT * FROM policy_decisions WHERE id=?',(prior['pid'],)).fetchone();c=db.execute('SELECT * FROM commitments WHERE source=?',('telos:native:tower:'+prior['pid'],)).fetchone()
            for i in range(65):
                pid='unverified-index-'+str(i);pv=dict(p);pv['id']=pid;cv=dict(c);cv.update(id='unverified-commitment-'+str(i),source='telos:native:tower:'+pid,updated_tick=store.tick+100+i)
                for table,vals in [('policy_decisions',pv),('commitments',cv)]:db.execute('INSERT INTO '+table+' ('+','.join(vals)+') VALUES ('+','.join('?' for _ in vals)+')',tuple(vals.values()))
        check('unverified newer rows never count',a.completed(brain,provider)==[])
        check('protected old receipt survives 64-row window',a.history_for_goals(brain,provider,[{'prior_policy_id':prior['pid']}])==[prior])
        snap=provider.snapshot();dup=copy.deepcopy(snap);e=next(e for e in dup['events'] if e.get('policyRef')==prior['pid'] and e['kind']=='completed');dup['events'].append(copy.deepcopy(e))
        with patch.object(provider,'snapshot',return_value=dup):check('duplicate source withheld',a.completed(brain,provider,policies={prior['pid']})==[])
        with store.transaction() as db:db.execute('UPDATE memories SET external=1 WHERE id=?',(prior['mid'],))
        check('externalized prior withheld',a.history_for_goals(brain,provider,[{'prior_policy_id':prior['pid']}])==[])
    # Controlled ownership fixtures, not real prospective commitments.
    g=dict(id='goal',description='return to library to read',prior_policy_id='prior',prior_memory_id='memory',origin_policy_id='origin',target='read',room='library',epoch='epoch',importance=.7)
    prior=ep('read','library',pid='prior',mid='memory',text='I read a volume about astronomy.',tick=1,seq=1);other=ep('walk','garden',pid='other',tick=12,seq=2)
    row=dict(id='goal',created_tick=4);origin=dict(key=ti.RECORD+'prospective:goal',phase='intention',tick=4,content=[dict(organ='Telos',mode='intention',text='I intend to return to library to read.',source_refs=['goal','memory'],external=False)]);h=[origin];meta={};s=Mock();s.tick=20;s.open_commitments.return_value=[row];s.meta.side_effect=meta.get;s.digest.return_value='d';s.open_concerns.return_value=[];brain=NS(store=s);provider=Mock();provider.snapshot.return_value={'epoch':'epoch'};subject=Mock();subject.verify_history.side_effect=lambda:h;subject.commitment_event.return_value=object()
    with patch.object(tp,'_active',return_value=[g]),patch.object(ti,'TowerIpseity',return_value=subject),patch.object(a,'history_for_goals',return_value=[other,prior]):
        check('owned interrupted goal eligible',len(a.owned_goals(brain,provider))==1)
        gap=a.gaps(brain,provider)[0];check('no answer leakage',gap[0]==.7 and gap[1]==a.GAP+'goal' and 'astronomy' not in gap[2] and gap[2]=='What do I remember of my intention to return to library to read?')
        with patch.object(a,'history_for_goals',return_value=[prior]):check('no interruption no gap',a.gaps(brain,provider)==[])
        with patch.object(a,'history_for_goals',return_value=[other,dict(prior,mid='wrong')]):check('wrong prior no gap',a.gaps(brain,provider)==[])
        provider.snapshot.return_value={'epoch':'foreign'};check('foreign epoch no gap',a.gaps(brain,provider)==[]);provider.snapshot.return_value={'epoch':'epoch'}
        s.open_commitments.return_value=[];check('closed goal no gap',a.gaps(brain,provider)==[]);s.open_commitments.return_value=[row]
        h.clear();check('missing ownership no gap',a.gaps(brain,provider)==[]);h.append(origin)
        h.append(dict(key=ti.RECORD+'recollection:rec',tick=12,content=[dict(organ='Mnemosyne',mode='recollection',text='I recall reading.',source_refs=['rec'],external=False)]));meta['mnemosyne:p6:recall:rec']=json.dumps(dict(source_memory='wrong',world_fact_created=False,subject_text='I recall reading.'))
        check('wrong recollection no suppression',len(a.gaps(brain,provider))==1)
        meta['mnemosyne:p6:recall:rec']=json.dumps(dict(source_memory='memory',world_fact_created=False,subject_text='I recall reading.'))
        check('verified matching recall suppresses new gap',a.gaps(brain,provider)==[] and len(a.gaps(brain,provider,include_remembered=True))==1)
        counts=dict(reactivation=0,gap=0,habituation=0,acquisition=0)
        def appraisal(*args,**kw):return dict(scores={'read':.05},links={'read':['goal']},deferred_owned_goals={})
        with patch.object(tp,'assess',appraisal),a.installed('T',provider,counts):
            check('reactivation capped',tp.assess(brain,provider,None,None,None,None,owned_commitments={'goal':'yes'})['scores']['read']==.065 and counts['reactivation']==1)
            check('unowned no pressure',tp.assess(brain,provider,None,None,None,None,owned_commitments={})['scores']['read']==.05)
        def deferred(*args,**kw):return dict(scores={'read':0.},links={'read':['goal']},deferred_owned_goals={'goal':'currently_unavailable'})
        with patch.object(tp,'assess',deferred),a.installed('T',provider,counts):check('deferred no pressure',tp.assess(brain,provider,None,None,None,None,owned_commitments={'goal':'yes'})['scores']['read']==0.)
        with tempfile.TemporaryDirectory() as tmp:
            dbpath=pathlib.Path(tmp)/'policy.db'
            def conn():
                db=sqlite3.connect(dbpath);db.row_factory=sqlite3.Row;return db
            s.connect.side_effect=conn
            with contextlib.closing(conn()) as db:
                db.execute('CREATE TABLE policy_decisions(id,tick,trigger,selected_action,state_pressure_json)');db.execute('INSERT INTO policy_decisions VALUES(?,?,?,?,?)',('r',20,mp._TRIGGER,'recall',json.dumps(dict(origin='subject_owned_prospective_gap',selected_gap_ids=[gap[1]],question_sha256=hashlib.sha256(gap[2].encode()).hexdigest()))));db.commit()
            with a.installed('M',provider,counts):
                check('selected current goal gap resolves',dr.selected_recall_question(brain,'r')==gap[2]);s.tick=21;check('stale selected gap rejected',dr.selected_recall_question(brain,'r') is None);s.tick=20
                with contextlib.closing(conn()) as db:db.execute("UPDATE policy_decisions SET state_pressure_json='{}'");db.commit()
                check('absent selected gap rejected',dr.selected_recall_question(brain,'r') is None)
    return dict(passed=len(passed),checks=passed,actual_completed=len(episodes),scope='actual receipt lookup and artificial index pressure; pure route and mocked ownership/selection guards, no positive autonomous M/T')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=pathlib.Path);p.add_argument('final',type=pathlib.Path);x=p.parse_args();print(json.dumps(run(x.root,x.final),indent=2))
