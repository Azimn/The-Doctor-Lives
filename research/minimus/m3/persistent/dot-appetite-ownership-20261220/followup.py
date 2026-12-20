"""Signed controlled follow-up on a true acknowledged Tower checkpoint."""
import hashlib
import hmac
import json
from pathlib import Path
import os
import sqlite3
import subprocess
import sys

def exercise(exe, db, epoch, keypath, question, body, actor="Henry Frankenstein", mode="legacy", phase="first", prior=None):
    shell_env = dict(__import__('os').environ, MINIMUS_EXPERIMENT_PREFER_HEARD_CONTEXT="1",
        MINIMUS_EXPERIMENT_TOWER_TOPICAL_REPLY="1", MINIMUS_EXPERIMENT_TOWER_REJOINDER_DEDUP="1",
        MINIMUS_EXPERIMENT_TOWER_QUIET_REPEAT="1",
        MINIMUS_EXPERIMENT_TOWER_DIRECT_QUOTE_QUESTION="1" if mode!="wrapper-off" else "0")
    world=db.parent/'world.json'
    runtime=Path(os.environ['TOWER_TEST_RUNTIME'])
    tower=os.environ['TOWER_TEST_ROOT']
    node=['node',str(runtime/'tower_provider/tower_lifecycle.js'),tower,str(world),epoch,str(db),exe,keypath,'cycle']
    def live_revision():
        js = "const {TowerReadProvider}=require(process.argv[1]); console.log(new TowerReadProvider(...process.argv.slice(2)).snapshot().revision);"
        return subprocess.check_output(['node','-e',js,str(runtime/'tower_provider/tower_read_provider.js'),tower,str(world),epoch],text=True).strip()
    def finish_world(policy):
        r=json.loads(subprocess.check_output(node,text=True,env=shell_env))
        assert r['policy']==policy and r['completed'] and r['terminal'],r
        assert len([a for a in r['admitted'] if a.get('intention_closed')])==1
        return dict(policy_id=policy,completion_verified=True)
    src = bytes.fromhex(Path(keypath).read_text().strip())
    def call(cmd, *args, expected=0):
        r = subprocess.run([exe,cmd,str(db),*map(str,args)], env=shell_env, check=False, capture_output=True, text=True)
        if r.returncode!=expected: raise RuntimeError((cmd,r.returncode,r.stderr))
        if expected: return None
        return json.loads(r.stdout)
    def sign(domain,*args):
        return hmac.new(src,'\n'.join((domain,'pretorius',epoch,*map(str,args))).encode(),hashlib.sha256).hexdigest()
    def put(name,text):
        p=db.parent/name;p.write_text(text,encoding='utf-8');return p
    def state():
        s=call('certified-quiet-inspect')
        return int(s['waking_tick']),s['state_revision'],s['checkpoint_sha256'],call('certified-fingerprint')['state_sha256']
    def speech(actor, tag, text):
        tick, rev, cp, fp=state()
        tag=hashlib.sha256(tag.encode()).hexdigest()[:48]
        v=json.dumps([float(os.environ.get("FIX_VALENCE","0.2")),0,.5,0,0,0,0,0,0,0,0,0],separators=(',',':'))
        token=sign('MINIMUS:AS004:tower-social:v1','observation',tag,tick+1,rev,cp,fp,'',actor,v,text)
        return call('certified-tower-social',epoch,'observation',tag,tick+1,'',put('text',text),put('token',token),actor,put('vector',v))
    def row(k):
        with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True) as d:
            q=d.execute('select value from meta where key=?',(k,)).fetchone()
        return json.loads(q[0]) if q else None

    def sql(query, *args):
        with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True) as conn:
            return conn.execute(query,args).fetchall()
    orig=state()[3]
    rival="Rosa Brandl" if actor=="Henry Frankenstein" else "Henry Frankenstein"
    if mode in ('passive','passive-deliver'):
        target='expression:event-intent:'+prior['selected_question']
        competing='expression:event-intent:'+prior['competing_event']
        exact, rival_before = row(target), row(competing)
    else:
        received='I hear '+actor+' say: '+question if mode=='legacy' else 'I heard '+actor+' say, “'+question+'”'
        if mode=='wrong-actor': received='I heard '+rival+' say, “'+question+'”'
        asked=speech(actor,'controlled-question-'+phase,received)
        projection=row('expression:heard-moves:'+asked['memory_id'])
        if mode=='wrong-actor':
            assert projection is None
            assert row('expression:event-intent:'+asked['event_id']) is None
            return dict(mode=mode,initial=orig,received=received,authenticated_actor=actor,question_intent_created=False,projection=None)
        assert projection['content_sha256']==hashlib.sha256(received.encode()).hexdigest()
        if mode in ('wrapper-off','nested','compound'):
            assert not any(span['flags']&1 for span in projection['spans'])
            assert row('expression:event-intent:'+asked['event_id']) is None
            return dict(mode=mode,initial=orig,received=received,question_intent_created=False,projection=projection['spans'])
        if mode=='wrapper-on':
            parts=projection['spans']; assert len(parts)==1 and parts[0]['flags']==1
            t=received.encode(); span=parts[0]
            assert t[span['offset']:span['offset']+span['length']].decode()==question
        other = speech(rival,'controlled-other','I hear '+rival+' say: May I see the ledger?') if prior is None else None
        target='expression:event-intent:'+asked['event_id']
        competing='expression:event-intent:'+(other['event_id'] if other else prior['competing_event'])
        earlier = None if prior is None else 'expression:event-intent:'+prior['selected_question']
        if earlier:
            assert row(earlier)['answer_outcome']=='not_established'
            assert row(earlier)['reply_memory_id']==prior['receipt_id']
            earlier_row=row(earlier)
        unresolved=row(target); other_old=row(competing)
        assert unresolved['status']==other_old['status']=='unresolved'
    revtag=live_revision()
    tick,rev,cp,fp=state()
    text='I am in my laboratory. I see '+actor+'. '+body
    token=sign('MINIMUS:AS004:tower-receipt:v1','observation',revtag[:48],tick+1,rev,cp,fp,'',text)
    call('certified-tower-sense',epoch,'observation',revtag[:48],tick+1,'',put('text',text),put('token',token))
    tick,rev,cp,fp=state()
    offers=json.dumps([dict(key='converse',text='I could converse with '+actor+'.',tendency='approach',regulatory=0)],separators=(',',':'))
    token=sign('MINIMUS:AS004:tower-situated:v1','observation',revtag,tick,rev,cp,fp,offers)
    out=call('certified-tower-situated',epoch,'observation',revtag,put('offers',offers),put('token',token))
    p=out['policy_id']
    selected=json.loads(sql('select state_pressure_json from policy_decisions where id=?',p)[0][0])
    preview=call('certified-tower-expression-preview',epoch,p)
    intent=row('expression:tower-intent:'+p)
    if mode in ('passive','passive-deliver'):
        assert (intent or {}).get('reply_candidate') is None
        assert preview.get('content') not in ('Yes, I am tired.', 'No, I am not tired.')
        delivered=None
        if mode=='passive-deliver':
            finish_world(p)
            written=(Path(str(db)+'.written-transcript')/(p+'.txt')).read_text()
            assert written==preview['content']
            assert sql('select content,state from emissions where delivery_key=?',preview['key'])==[(written,'acknowledged')]
            assert sql('select count(*) from memories where source=?','local-emission:'+preview['key'])==[(1,)]
            delivered=written
        assert row(target)==exact and row(competing)==rival_before
        return dict(mode=mode,observation=text,old_answer_outcome=exact['answer_outcome'],
                    delivered=delivered,
                    prepared=preview.get('state'),non_answer_preview=preview.get('content'),
                    original_question_unchanged=True,competing_question_unchanged=True)
    assert selected['social_context']['memory_id']==asked['memory_id'],selected
    answered=unresolved['intent']=='consider_reply'
    expected= {'I am not tired.':'No, I am not tired.',
               'I feel worn out.':'Yes, I am tired.'}.get(body) if question=='Are you tired?' else None
    if answered:
        assert intent['reply_candidate']['event_id']==asked['event_id']
        assert preview['content']==(expected or 'I heard your question, but I cannot give you a reliable answer.'), preview
        assert intent['intent']==('grounded_condition_reply' if expected else 'uncertainty_reply')
    else: assert intent.get('reply_candidate') is None
    assert row(target)==unresolved and row(competing)==other_old
    assert not sql('select id from memories where source=?','local-emission:'+preview['key'])
    # Leave the process after preparation. A distinct process handles bad ACK
    # and another reopens the pending preview before the written sink is filled.
    before=state()[3]
    call('certified-tower-expression-ack',epoch,p,put('invalid-token','0'*64),expected=2)
    assert state()[3]==before
    assert call('certified-tower-expression-preview',epoch,p)==preview
    sink=db.parent/('transcript-'+phase+'.txt')
    with sink.open('xb') as f:
        f.write(preview['content'].encode()); f.flush(); os.fsync(f.fileno())
    assert hashlib.sha256(sink.read_bytes()).hexdigest()==preview['digest']
    fields=('MINIMUS:tower-written-sink:v1',epoch,p,preview['key'],preview['digest'],'local-written-transcript')
    token=put('ack-token-'+phase,hmac.new(src,'\n'.join(fields).encode(),hashlib.sha256).hexdigest())
    ack=call('certified-tower-expression-ack',epoch,p,token); after=state()[3]
    replay=call('certified-tower-expression-ack',epoch,p,token)
    assert replay['replayed'] and replay['memory_id']==ack['memory_id'] and state()[3]==after
    assert row(competing)==other_old
    actual=row(target)
    if answered:
        assert actual['status']=='responded' and actual['reply_memory_id']==ack['memory_id']
        outcome = ('established' if expected else 'not_established') if os.environ.get('DISPOSITION')=='1' else None
        assert actual.get('answer_outcome')==outcome,actual
        prepared_version=1 if os.environ.get('DISPOSITION')=='1' else None
        assert intent.get('reply_outcome_version')==prepared_version
        new_exe=os.environ.get('NEW_REPLAY_EXE')
        if new_exe:
            old_exe=exe; exe=new_exe
            upgraded=call('certified-tower-expression-ack',epoch,p,token)
            assert upgraded['replayed'] and upgraded['memory_id']==ack['memory_id']
            exe=old_exe
            assert state()[3]==after and row(target)==actual
    else: assert actual==unresolved
    if earlier:
        assert row(earlier)==earlier_row
        assert prior['receipt_id']!=ack['memory_id']
        assert sql('select count(*) from memories where id=?' ,prior['receipt_id'])==[(1,)]
        after_followup=state()[3]
        original_ack=call('certified-tower-expression-ack',epoch,prior['policy_id'],db.parent/'ack-token-first')
        assert original_ack['replayed'] and original_ack['memory_id']==prior['receipt_id']
        assert state()[3]==after_followup and row(earlier)==earlier_row
    perceived=sql('select id,text from memories where source=?','local-emission:'+preview['key'])
    assert len(perceived)==1 and perceived[0][0]==ack['memory_id'] and preview['content'] in perceived[0][1]
    physical = finish_world(p)
    assert row(target)==actual and row(competing)==other_old
    if earlier: assert row(earlier)==earlier_row
    return dict(physical=physical,policy_id=p,old_ack_replayed_after_followup=bool(earlier),answer_outcome=actual.get('answer_outcome'),legacy_receipt_replayed_on_upgrade=bool(os.environ.get('NEW_REPLAY_EXE')),mode=mode,actor=actor,question=question,projection=projection["spans"],observation=text,selected_question=asked['event_id'], initial=orig,
                competing_event=competing.removeprefix('expression:event-intent:'),earlier_receipt_unchanged=bool(earlier),question_decision=unresolved['intent'],actual_written=preview['content'],reply_kind=intent['intent'],
                factual_answer_delivered=bool(answered and expected), reply_delivered=answered,
                exact_question_closed=actual['status']=='responded',other_unchanged=True,
                forged_ack_refused=True,cold_replay_same=True,self_heard_once=True,receipt_id=ack['memory_id'])
if __name__=='__main__':
    exe, db, epoch, key, body, *rest = sys.argv[1:]
    os.environ['DISPOSITION']='1'
    path=Path(db)
    first=exercise(exe,path,epoch,key,'Are you tired?','I feel well.',mode='wrapper-on')
    assert first['answer_outcome']=='not_established'
    second=exercise(exe,path,epoch,key,'Are you tired?',body,mode=rest[0] if rest else 'wrapper-on',phase='followup',prior=first)
    print(json.dumps(dict(first=first,second=second),indent=2))
