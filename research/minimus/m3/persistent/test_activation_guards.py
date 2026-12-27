"""Controlled guards. Mocked ownership fixtures are not autonomous evidence."""
import contextlib,copy,hashlib,json,math,pathlib,sqlite3,sys,tempfile
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
import activation as a

def run(root,final):
    sys.path.insert(0,str(root))
    from doctor_lives import tower_prospective as tp,tower_ipseity as ti,mnemosyne_pilot as mp,dream_resurfacing as dr
    from doctor_lives.small_tower import SmallTowerSource
    from doctor_lives.store import BrainStore
    import shutil
    passed=[]
    def check(name,value):assert value,name;passed.append(name)
    def ep(action='walk',room='garden',peer=False,**kw):return dict(action=action,room=room,peer=peer,**kw)
    check('empty load',a.load_weights([], 'walk','garden')==0)
    check('recency',a.load_weights([ep(),ep('eat'),ep()], 'walk','garden')==1+.75**2)
    check('wrong room',a.load_weights([ep(room='library')],'walk','garden')==0)
    check('peer context',a.load_weights([ep('converse',peer=False),ep('converse',peer=True)],'converse','garden',True)==.75 and a.load_weights([ep('converse',peer=True)],'converse','garden',False)==0)
    check('bounded window',a.load_weights([ep()]*9,'walk','garden')==sum(.75**i for i in range(8)))
    check('bounded penalty',all(-.04<a.habituation(n)<=0 for n in range(100)))
    check('recovery after other activity',a.habituation(.75)>a.habituation(1))
    check('urgent needs excluded',not a.DISCRETIONARY.intersection({'sleep','rest','eat','cook','draw_water','gather_fuel'}))
    with tempfile.TemporaryDirectory() as tmp:
        tmp=pathlib.Path(tmp);shutil.copytree(final,tmp/'actual');store=BrainStore(tmp/'actual/state/brain.sqlite3');brain=NS(store=store);provider=SmallTowerSource(root/'pinned-tower',tmp/'actual/world.json');episodes=a.completed(brain,provider)
        check('actual source completions',len(episodes)>0 and len({x['seq'] for x in episodes})==len(episodes))
        first=episodes[0]
        with store.transaction() as db:db.execute('UPDATE memories SET external=1 WHERE id=?',(first['mid'],))
        check('externalized receipt withheld',first['pid'] not in {x['pid'] for x in a.completed(brain,provider)})
    g=dict(id='goal',description='return to library to read',prior_policy_id='prior',prior_memory_id='memory',origin_policy_id='origin',target='read',room='library',epoch='epoch',importance=.7)
    prior=ep('read','library',pid='prior',mid='memory',text='I read a volume in my library.',tick=1);other=ep('walk','garden',pid='other',tick=12)
    row=dict(id='goal',created_tick=4);origin=dict(key=ti.RECORD+'prospective:goal',phase='intention',tick=4,content=[dict(organ='Telos',mode='intention',text='I intend to return to library to read.',source_refs=['goal','memory'])]);h=[origin];meta={};s=Mock();s.tick=20;s.open_commitments.return_value=[row];s.meta.side_effect=meta.get;s.digest.return_value='d';s.open_concerns.return_value=[];brain=NS(store=s);provider=Mock();provider.snapshot.return_value={'epoch':'epoch'};subject=Mock();subject.verify_history.side_effect=lambda:h;subject.commitment_event.return_value=object()
    with patch.object(tp,'_active',return_value=[g]),patch.object(ti,'TowerIpseity',return_value=subject),patch.object(a,'completed',return_value=[other,prior]):
        check('owned interrupted goal eligible',len(a.eligible_goals(brain,provider))==1)
        gap=a.gaps(brain,provider)[0];check('exact bounded self question',gap[0]==.7 and gap[1]==a.GAP+'goal' and 'I read a volume' in gap[2])
        with patch.object(a,'completed',return_value=[prior]):check('no interruption no gap',a.gaps(brain,provider)==[])
        with patch.object(a,'completed',return_value=[other,dict(prior,mid='wrong')]):check('wrong prior no gap',a.gaps(brain,provider)==[])
        provider.snapshot.return_value={'epoch':'other'};check('foreign epoch no gap',a.gaps(brain,provider)==[]);provider.snapshot.return_value={'epoch':'epoch'}
        s.open_commitments.return_value=[];check('closed goal no gap',a.gaps(brain,provider)==[]);s.open_commitments.return_value=[row]
        h.clear();check('no admission no gap',a.gaps(brain,provider)==[]);h.append(origin)
        h.append(dict(key=ti.RECORD+'recollection:rec',tick=12,content=[dict(organ='Mnemosyne',mode='recollection',text='I recall reading.',source_refs=['rec'],external=False)]));meta['mnemosyne:p6:recall:rec']=json.dumps(dict(source_memory='wrong',world_fact_created=False,subject_text='I recall reading.'))
        check('wrong recollection does not resolve gap',len(a.gaps(brain,provider))==1)
        meta['mnemosyne:p6:recall:rec']=json.dumps(dict(source_memory='memory',world_fact_created=False,subject_text='I recall reading.'))
        check('matched admitted recollection suppresses new gap',a.gaps(brain,provider)==[] and len(a.gaps(brain,provider,include_remembered=True))==1)
        def appraisal(*args,**kw):return dict(scores={'read':.05},links={'read':['goal']},deferred_owned_goals={})
        counts=dict(reactivation=0,gap=0,habituation=0)
        with patch.object(tp,'assess',appraisal),a.installed('T',provider,counts):
            x=tp.assess(brain,provider,None,None,None,None,owned_commitments={'goal':'I still intend to return to library to read.'});check('reactivation capped',x['scores']['read']==.065 and counts['reactivation']==1)
            x=tp.assess(brain,provider,None,None,None,None,owned_commitments={});check('not owned no pressure',x['scores']['read']==.05)
        def deferred(*args,**kw):return dict(scores={'read':0.},links={'read':['goal']},deferred_owned_goals={'goal':'currently_unavailable'})
        with patch.object(tp,'assess',deferred),a.installed('T',provider,counts):check('deferred no pressure',tp.assess(brain,provider,None,None,None,None,owned_commitments={'goal':'yes'})['scores']['read']==0.)
        check('age and matched recall modulation',math.isclose(a.reactivation(.7,4,False),.007) and math.isclose(a.reactivation(.7,8,True),.028))
        with tempfile.TemporaryDirectory() as tmp:
            dbpath=pathlib.Path(tmp)/'policy.db'
            def conn():
                db=sqlite3.connect(dbpath);db.row_factory=sqlite3.Row;return db
            s.connect.side_effect=conn
            with contextlib.closing(conn()) as db:
                db.execute('CREATE TABLE policy_decisions(id,tick,trigger,selected_action,state_pressure_json)');db.execute('INSERT INTO policy_decisions VALUES(?,?,?,?,?)',('r',20,mp._TRIGGER,'recall',json.dumps(dict(selected_gap_ids=[gap[1]],question_sha256=hashlib.sha256(gap[2].encode()).hexdigest()))));db.commit()
            with a.installed('M',provider,counts):
                check('selected current gap resolves',dr.selected_recall_question(brain,'r')==gap[2]);s.tick=21;check('stale gap rejected',dr.selected_recall_question(brain,'r') is None);s.tick=20
                with contextlib.closing(conn()) as db:db.execute("UPDATE policy_decisions SET state_pressure_json='{}'");db.commit()
                check('missing selected gap rejected',dr.selected_recall_question(brain,'r') is None)
    return dict(passed=len(passed),checks=passed,actual_completed=len(episodes),scope='actual H receipt verification; controlled mock M/T guards, not authenticated positive integration')
if __name__=='__main__':print(json.dumps(run(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2])),indent=2))
