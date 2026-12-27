"""IC-003 founder arms; one clean process per opportunity."""
import argparse,contextlib,json,os,pathlib,shutil,sqlite3,subprocess,sys,time,uuid
from unittest.mock import patch
from ic_integrated import verify,configure,inspect
from activation import installed
ARMS=('reference','H','M','T','HMT')
def worker(root,archive,arm,base,index):
    configure(root,archive)
    from doctor_lives.small_tower import run_tower_pulse,SmallTowerSource
    provider=SmallTowerSource(root/'pinned-tower',base/'world.json');counts=dict(habituation=0,gap=0,reactivation=0)
    ids=(uuid.UUID(int=(index+1)*100000+j+1) for j in range(99999))
    with patch('uuid.uuid4',side_effect=lambda:next(ids)),installed(arm,provider,counts):
        p=run_tower_pulse(base/'state',root/'pinned-tower',base/'world.json',authorize=True,steps=100,_background_lease='minimus-ic003',_background_every_ticks=10,_background_during_activity=True,require_phantasmagorium=True)
    state=inspect(base/'state',base/'world.json',root/'pinned-tower');db=sqlite3.connect(base/'state'/'brain.sqlite3');db.row_factory=sqlite3.Row
    with contextlib.closing(db):
        row=db.execute('SELECT action_scores_json,state_pressure_json FROM policy_decisions WHERE id=?',(p['policy_id'],)).fetchone();audit=json.loads(row['state_pressure_json']) if row else {};scores=json.loads(row['action_scores_json']) if row else {}
        state['candidate_count']=len((audit.get('prospective_goals') or {}).get('candidates',{}));state['scores']=scores;state['physical_cue_pressure']=audit.get('physical_cue_pressure',{})
        state['recall_audits']=[dict(id=r['id'],action=r['selected_action'],audit=json.loads(r['state_pressure_json'])) for r in db.execute("SELECT id,selected_action,state_pressure_json FROM policy_decisions WHERE trigger='preview_endogenous_recall_v01' ORDER BY rowid")]
    return dict(choice=p['choice'],policy=p['policy_id'],calls=counts,state=state)
def run(root,archive,work):
    verify(root,archive);configure(root,archive)
    from doctor_lives.small_tower import initialize_tower,verify_source
    from doctor_lives.canonical_background import issue,BackgroundLease
    verify_source(root/'pinned-tower');work.mkdir(parents=True);base=work/'base';base.mkdir();initialize_tower(base/'state',root/'pinned-tower',base/'world.json',epoch='minimus-ic003');issue(base/'state',BackgroundLease('minimus-ic003',24,1,1,time.time_ns()//1000000+86400000),authorized=True)
    for arm in ARMS:shutil.copytree(base,work/arm)
    active=set(ARMS);out=work/'pulses.jsonl'
    for i in range(24):
        children={arm:subprocess.Popen([sys.executable,str(__file__),'--root',str(root),'--archive',str(archive),'--worker',arm,'--base',str(work/arm),'--index',str(i)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for arm in ARMS if arm in active}
        for arm,child in children.items():
            stdout,stderr=child.communicate(timeout=180)
            if child.returncode:r={'error':stderr[-8000:],'exit':child.returncode};active.remove(arm)
            else:r=json.loads(stdout)
            with out.open('a') as f:f.write(json.dumps(dict(pulse=i+1,arm=arm,result=r),ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
            if 'error' in r:print('ERROR',i+1,arm,r['error'],flush=True)
            else:print(i+1,arm,r['choice'],'goals',len(r['state']['goals']),'dream',len(r['state']['dreams']),'recall',len(r['state']['recalls']),'calls',r['calls'],flush=True)
        if not active:break
    verify(root,archive);verify_source(root/'pinned-tower')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--work',type=pathlib.Path);p.add_argument('--worker',choices=ARMS);p.add_argument('--base',type=pathlib.Path);p.add_argument('--index',type=int);a=p.parse_args()
    if a.worker:print(json.dumps(worker(a.root,a.archive,a.worker,a.base,a.index),ensure_ascii=False))
    else:run(a.root,a.archive,a.work)
