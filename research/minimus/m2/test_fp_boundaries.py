"""Native CLI, governed renderer and original source custody negative controls."""
import argparse,contextlib,ctypes as C,hashlib,json,pathlib,shutil,subprocess,sys,tempfile
from collections import Counter
from types import SimpleNamespace
from test_first_person import Native,verify,OUT_OK
import first_person_adapter as bridge
import canonical_adapter

def run(a):
    verify(a.root);sys.path.insert(0,str(a.root))
    from doctor_lives import first_person_governance as g
    from doctor_lives.tower_ipseity import TowerIpseity
    from doctor_lives.store import BrainStore
    from doctor_lives.phenomenology import PhenomenalMode,SubjectiveSourceKind
    n=Native(a.fp);checks=[];matrix=0
    def check(name,ok):assert ok,name;checks.append(name)
    names=g._BINDINGS.self_names;verbs='is was has had believes believed thinks thought wants wanted needs needed says said seems appears feels felt knows knew considers considered remembers remembered understands understood should would will might must'.split()
    for name in names:
        for verb in verbs:
            clause=f'{name} {verb} tired.'
            for s in (f'I think that {clause}',f'I believe that {clause}',f'I know. {clause}',f'I hear “{clause}”',f'I hear "{clause}"',f'I know. The report says {clause}',f'I know.\n{clause}',f'I know.{clause}',f'I know. {clause} He also felt cold.',f'I hear {name}, friend.',f'I think that {clause.upper()}'):
                assert bool(n.flags(s.encode())&OUT_OK)==g.admissible_output(s),s;matrix+=1
        for head in 'perspective story view motives intentions thoughts feelings memories experience'.split():
            for s in (f"I consider {name}'s {head}.",f"I hear “{name}'s {head}.”",f"I consider é{name}' {head}.",f"I consider A{name}' {head}."):
                assert bool(n.flags(s.encode())&OUT_OK)==g.admissible_output(s),s;matrix+=1
        for verb in 'want wish need seek hope yearn'.split():
            for s in (f'I {verb} {name} to rest.',f'I hear “I {verb} {name} to rest.”',f'I know. {name}, listen.'):
                assert bool(n.flags(s.encode())&OUT_OK)==g.admissible_output(s),s;matrix+=1
    n.close()
    cases=[('--project','Pretorius remembers tea.',0,g.first_person_line('Pretorius remembers tea.')),('--project','I feel café warmth.',0,'I feel café warmth.'),('--strict','I see state_version',1,''),('--unchanged','I feel cold.',0,'valid\n'),('--unchanged',' I feel cold.',1,'rejected\n'),('--unchanged','Pretorius feels cold.',1,'rejected\n'),('--output','I think that Pretorius is cold.',1,'rejected\n'),('--output','I hear “Pretorius is cold.”',0,'valid\n'),('--output','I want Pretorius to rest.',1,'rejected\n'),('--output','I think. Pretorius, listen.',1,'rejected\n'),('--output','I consider another person.',0,'valid\n')]
    for i,(mode,s,rc,out) in enumerate(cases):
        p=subprocess.run([str(a.exe),mode],input=s.encode(),capture_output=True,env={'PATH':'/nonexistent'});check('native CLI '+str(i),p.returncode==rc and p.stdout.decode()==out)
    p=subprocess.run([str(a.exe),'--project'],input=b'\xff',capture_output=True,env={'PATH':'/nonexistent'});check('CLI malformed UTF8 rejected',p.returncode==1)
    before=hashlib.sha256(a.frozen.read_bytes()).hexdigest();calls=Counter();core=Counter()
    with tempfile.TemporaryDirectory() as t:
        db=pathlib.Path(t)/'brain.sqlite3';shutil.copyfile(a.frozen,db);store=BrainStore(db)
        class Holder:pass
        brain=Holder();brain.store=store;brain.neural=SimpleNamespace(tick=0);subject=TowerIpseity(brain);digest=store.digest()
        with bridge.installed(a.root,a.fp,calls),canonical_adapter.installed(a.core,core):
            check('valid own speech retained',g.govern_renderer(lambda _: 'I feel cold.')('I observe the room.')=='I feel cold.')
            check('third-person self narration rejected',g.govern_renderer(lambda _: 'I think that Pretorius is cold.')('I observe the room.')==g._FALLBACK)
            check('self-address rejected',g.govern_renderer(lambda _: 'I want Pretorius to rest.')('I observe the room.')==g._FALLBACK)
            check('attributed quotation retained',g.govern_renderer(lambda _: 'I hear “Pretorius is cold.”')('I observe the room.')=='I hear “Pretorius is cold.”')
            for text in ('I see a cup.','I have this account in mind, without claiming I witnessed it: “The cup is full.”'):
                assert g.first_person_line(text)==text
                try:subject.validate_ingress(SimpleNamespace(text=text,source='untrusted',kind='percept',external=False),None)
                except PermissionError:checks.append('valid grammar cannot authorize raw ingress')
                else:raise AssertionError('raw ingress accepted')
            event=subject.event('Mnemosyne','I recall a cup.',PhenomenalMode.RECOLLECTION,attribution=SubjectiveSourceKind.SELF_OBSERVED)
            try:
                with store.transaction() as conn:subject.record(conn,'recollection:forged',(event,),phase='private_experience')
            except PermissionError:checks.append('valid recollection text cannot mint grant')
            else:raise AssertionError('ungranted recollection accepted')
            check('no native history mutation',core['append']==0)
        check('scratch original digest unchanged',store.digest()==digest)
    check('source database unchanged',hashlib.sha256(a.frozen.read_bytes()).hexdigest()==before)
    return dict(renderer_matrix=matrix,checks=len(checks),passed=checks,native_calls=dict(calls))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('root','fp','exe','core','frozen'):p.add_argument('--'+name,type=pathlib.Path,required=True)
    a=p.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    print(json.dumps(run(a),indent=2))
