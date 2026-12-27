"""Research-only fixed-renderer paired Expression and acknowledgement controls."""
import argparse
from contextlib import closing, nullcontext
import json, shutil, sqlite3, tempfile, uuid
from pathlib import Path
from unittest.mock import patch
from test_tower_substitution import Bridge, Net, verify_kit, verify_source, inspect, match_scores, compare_arrays, digest, BrainStore
from test_host_controls import inventory, EXPECTED, NAME
from doctor_lives.ipseity_local import local_turn
from doctor_lives.speech_emission import SpeechSinkAck, SpeechEmissionUncertain, digest as text_digest
from doctor_lives.tower_ipseity import verify_subject_history
from importlib.metadata import version

TEXT='What are you considering today?'
REPLY='I shall consider the matter carefully.'
ARMS=('python','native')


def rows(path,query):
    with closing(sqlite3.connect(path)) as db:return [list(x) for x in db.execute(query)]


def run(work,base,tower):
    verify_kit();verify_source(tower);assert version('synthetic-ipseity')=='0.9.11'
    assert digest((base/'state'/NAME).read_bytes())==EXPECTED
    original=inventory(base);before=inspect(base/'state');tick=Net.load(base/'state'/NAME).tick
    bridge=Bridge(work);report={}
    for index,mode in enumerate(('no_sink','acknowledged','bad_ack')):
        outcomes={}; counts0=dict(bridge.counts)
        for arm in ARMS:
            root=work/(mode+'-'+arm);shutil.copytree(base,root);state=root/'state';world=inventory(root,True)
            contexts=[];writes=[];errors=[];sink_path=work/(mode+'-'+arm+'.txt')
            def render(context):contexts.append(context);return REPLY
            def sink(text,key):
                writes.append([text,key]);sink_path.write_text(text,encoding='utf-8')
                return SpeechSinkAck(key,'test-file',text_digest(text) if mode=='acknowledged' else '0'*64)
            ids=(uuid.UUID(int=(index+30)*100000+j+1) for j in range(99999))
            kwargs=dict(renderer=render,emit=None if mode=='no_sink' else sink,now_ms=2000000000000)
            with patch('uuid.uuid4',side_effect=lambda:next(ids)),(bridge.installed() if arm=='native' else nullcontext()):
                try:reply=local_turn(state,user_text=TEXT,**kwargs)
                except SpeechEmissionUncertain as exc:
                    if mode!='bad_ack':raise
                    errors.append(type(exc).__name__);reply=None
                if mode=='bad_ack':
                    pre_resume=Net.load(state/NAME).tick
                    try:local_turn(state,resume=True,**kwargs)
                    except SpeechEmissionUncertain as exc:errors.append(type(exc).__name__)
                    else:raise AssertionError('uncertain emission repeated')
                    assert Net.load(state/NAME).tick==pre_resume
            assert len(contexts)==1 and len(writes)==(mode!='no_sink')
            if writes:assert sink_path.read_text()==REPLY
            assert reply==(None if mode=='bad_ack' else REPLY)
            assert errors==(['SpeechEmissionUncertain']*2 if mode=='bad_ack' else [])
            observed=inspect(state);net=Net.load(state/NAME);expected=2 if mode=='acknowledged' else 1
            assert net.tick==tick+expected and observed['waking_tick']==before['waking_tick']+expected
            with closing(BrainStore(state/'brain.sqlite3').connect()) as db:
                memory=[list(x) for x in db.execute("SELECT source,text,kind,evidence_class,external FROM memories WHERE source LIKE 'local-conversation:%' OR source LIKE 'local-emission:%' ORDER BY created_tick")]
                history=verify_subject_history(db)
            assert len(memory)==expected and memory[0][0].startswith('local-conversation:') and memory[0][2:] == ['communication','lived_runtime_memory',0], memory
            assert any(entry['phase']=='communication' and any(item['organ']=='Sensus' and item['attribution']=='told' and item['external'] and TEXT in item['text'] for item in entry['content']) for entry in history)
            if expected==2:
                assert memory[1][0].startswith('local-emission:') and memory[1][2]=='confirmed_written_utterance' and memory[1][4]==0 and REPLY in memory[1][1]
                assert any(item['organ']=='Expression' and item['mode']=='self_perception' and REPLY in item['text'] for entry in history for item in entry['content'])
            turn=rows(state/'local_turn_journal.sqlite3','SELECT stage FROM turns');speech=rows(state/'speech_emission.sqlite3','SELECT state,content,sink_id FROM emissions')
            assert turn==[['published' if mode=='bad_ack' else 'delivered']]
            assert speech==([] if mode=='no_sink' else [['acknowledged' if mode=='acknowledged' else 'emitting',REPLY,'test-file' if mode=='acknowledged' else None]])
            assert inventory(root,True)==world
            outcomes[arm]=dict(reply=reply,context=contexts[0],writes=writes,errors=errors,memory=memory,turn=turn,speech=speech,neural_tick=net.tick,waking_tick=observed['waking_tick'],memory_count=observed['memory_count'],history_count=observed['history_count'])
        assert outcomes['python']==outcomes['native'],mode
        a,b=(inspect(work/(mode+'-'+arm)/'state') for arm in ARMS)
        assert len(a['policies'])==len(b['policies']);max_score=0.
        for x,y in zip(a['policies'][len(before['policies']):],b['policies'][len(before['policies']):]):
            assert (x['trigger'],x['selected'])==(y['trigger'],y['selected']);max_score=max(max_score,match_scores(x['base'],y['base']),match_scores(x['scores'],y['scores']))
        ref,actual=(Net.load(work/(mode+'-'+arm)/'state'/NAME) for arm in ARMS)
        errors=compare_arrays(actual,ref);assert actual.rng.bit_generator.state==ref.rng.bit_generator.state
        counts={k:v-counts0[k] for k,v in bridge.counts.items()};assert counts['step']==(2 if mode=='acknowledged' else 1)
        summary=outcomes['python'];summary['context_sha256']=text_digest(summary.pop('context'));summary.update(native_calls=counts,max_abs=errors,max_policy_abs=max_score,policies=len(a['policies'])-len(before['policies']))
        report[mode]=summary
    assert inventory(base)==original;verify_kit();verify_source(tower)
    return dict(status='expression_component_pass',initial_tick=tick,cases=report,source_unchanged=True,base_unchanged=True,world_unchanged=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--tower-source',type=Path,required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='minimus-expression-') as tmp:print(json.dumps(run(Path(tmp),a.base.resolve(),a.tower_source.resolve()),indent=2))
