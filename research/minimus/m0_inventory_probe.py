"""Static function/write inventory plus bounded reference runtime coverage, not qualification."""
import argparse, ast, collections, hashlib, json, os, sys, tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
SRC=ROOT/'doctor_lives'


def scan():
    rows=[]
    for p in sorted(SRC.rglob('*.py')):
        tree=ast.parse(p.read_text(),filename=str(p));module=str(p.relative_to(ROOT))
        class Visit(ast.NodeVisitor):
            def __init__(self):self.scope=[];self.row=None
            def visit_ClassDef(self,node):
                self.scope.append(node.name);self.generic_visit(node);self.scope.pop()
            def visit_FunctionDef(self,node):
                old=self.row;self.scope.append(node.name)
                self.row=dict(module=module,name='.'.join(self.scope),line=node.lineno,end=node.end_lineno,decorator_line=min([node.lineno]+[x.lineno for x in node.decorator_list]),calls=[],write_candidates=[])
                rows.append(self.row);self.generic_visit(node);self.scope.pop();self.row=old
            visit_AsyncFunctionDef=visit_FunctionDef
            def visit_Call(self,node):
                if self.row is not None:
                    name=ast.unparse(node.func);self.row['calls'].append([node.lineno,name])
                    if name.rsplit('.',1)[-1] in {'execute','executemany','executescript','set_meta','write_text','write_bytes','save','checkpoint','commit','rollback','replace','rename','unlink','record','append_event','advance_tick','bump_state_version'}:
                        self.row['write_candidates'].append([node.lineno,name])
                self.generic_visit(node)
        Visit().visit(tree)
    return rows


def profile(tower):
    from doctor_lives.small_tower import initialize_tower,run_tower_pulse,verify_source
    from doctor_lives.cognition import PretoriusBrain
    from doctor_lives.ipseity_local import local_turn
    from doctor_lives.speech_emission import SpeechSinkAck,digest
    from doctor_lives.tower_ipseity import verify_subject_history
    from doctor_lives.store import BrainStore
    from contextlib import closing
    from unittest.mock import patch
    calls=collections.defaultdict(collections.Counter);phases={}
    def phase(name,fn):
        def tracer(frame,event,arg):
            if event=='call':
                path=frame.f_code.co_filename
                if path.startswith(str(SRC)+os.sep):
                    key=(str(Path(path).relative_to(ROOT)),frame.f_code.co_firstlineno,frame.f_code.co_qualname)
                    calls[name][key]+=1
        sys.setprofile(tracer)
        try:result=fn()
        finally:sys.setprofile(None)
        return result
    verify_source(tower)
    with tempfile.TemporaryDirectory(prefix='minimus-m0-') as tmp,patch.dict(os.environ,{'PRETORIUS_PHANTA_DONOR':''}):
        p=Path(tmp);s=p/'state';w=p/'world.json'
        phase('initialize',lambda:initialize_tower(s,tower,w,epoch='minimus-m0-observation'))
        for i in range(2):phases['pulse_'+str(i+1)]=phase('pulse_'+str(i+1),lambda:run_tower_pulse(s,tower,w,authorize=True,steps=100))['choice']
        def emit(text,key):
            (p/'output.txt').write_text(text);return SpeechSinkAck(key,'scratch-file',digest(text))
        phases['local_turn']=phase('local_turn',lambda:local_turn(s,user_text='What are you considering today?',renderer=lambda _: 'I shall consider the matter carefully.',emit=emit,now_ms=2000000000000))
        phases['sleep']=phase('sleep',lambda:PretoriusBrain(s).sleep(ticks=4))
        phase('scalar_feedback',lambda:PretoriusBrain(s).record_action_outcome('explore',True,.75))
        with closing(BrainStore(s/'brain.sqlite3').connect()) as db:
            phases['history_entries']=len(verify_subject_history(db));phases['memory_count']=db.execute('SELECT COUNT(*) FROM memories').fetchone()[0]
    return calls,phases


def run(tower):
    rows=scan();calls,phases=profile(tower)
    bysite=collections.defaultdict(set)
    for name,counter in calls.items():
        for (module,line,qual),count in counter.items():bysite[(module,line)].add(name)
    for row in rows:
        key=(row['module'],row['decorator_line']);row['observed_phases']=sorted(bysite[key]);row['classification']='observed_in_bounded_fixture' if row['observed_phases'] else 'not_observed_in_bounded_fixture'
    return dict(status='bounded_inventory_observation',modules=len({str(p.relative_to(ROOT)) for p in SRC.rglob('*.py')}),definitions=len(rows),observed_definitions=sum(bool(r['observed_phases']) for r in rows),write_candidate_sites=sum(len(r['write_candidates']) for r in rows),observed_functions_with_write_candidates=sum(bool(r['observed_phases']) and bool(r['write_candidates']) for r in rows),phase_coverage={k:dict(unique_code_objects=len(v),calls=sum(v.values())) for k,v in calls.items()},observed_modules=len({r['module'] for r in rows if r['observed_phases']}),results=phases,functions=rows)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--tower-source',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args();a.report.write_text(json.dumps(run(a.tower_source.resolve()),indent=2)+'\n')
