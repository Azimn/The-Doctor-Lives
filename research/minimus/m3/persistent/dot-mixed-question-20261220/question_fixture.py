"""Signed controlled follow-up on a true acknowledged Tower checkpoint."""
import hashlib
import hmac
import json
from pathlib import Path
import os
import sqlite3
import subprocess
import sys

def exercise(exe, db, epoch, keypath, quiet):
    shell_env = dict(__import__('os').environ, MINIMUS_EXPERIMENT_PREFER_HEARD_CONTEXT="1",
        MINIMUS_EXPERIMENT_TOWER_TOPICAL_REPLY="1", MINIMUS_EXPERIMENT_TOWER_REJOINDER_DEDUP="1",
        MINIMUS_EXPERIMENT_TOWER_QUIET_REPEAT=str(int(bool(quiet))))
    src = bytes.fromhex(Path(keypath).read_text().strip())
    def call(cmd, *args):
        r = subprocess.run([exe,cmd,str(db),*map(str,args)], env=shell_env, check=False, capture_output=True, text=True)
        if r.returncode: raise RuntimeError((cmd,r.returncode,r.stderr))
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
    def rosa_question(): return speech('Rosa Brandl','controlled-rosa','I hear Rosa Brandl say: '+os.environ.get('FIX_QUESTION','Are you tired?'))
    def henry_question(): return speech('Henry Frankenstein','controlled-henry','I hear Henry Frankenstein say: Is the flask sealed?')
    initial=state()[3]
    if os.environ.get('FIX_HENRY_FIRST')=='1':
        henry=henry_question();rosa=rosa_question()
    else:
        rosa=rosa_question();henry=henry_question()
    repeat=speech('Rosa Brandl','controlled-repeat','I heard Rosa Brandl say, “Coal by weight, Doctor. The old account needs no ceremony.”')
    h='expression:event-intent:'+henry['event_id']; r='expression:event-intent:'+rosa['event_id']
    before_henry=row(h); before_rosa=row(r)
    assert before_rosa['intent'] in ('consider_reply','defer') and before_rosa['status']=='unresolved',before_rosa
    assert before_henry['status']=='unresolved'
    revtag=hashlib.sha256(b'controlled-mixed-repeat-and-question').hexdigest()
    tick, rev, cp, fp=state()
    text='I am in my laboratory. I see Rosa Brandl. I am not tired.'
    token=sign('MINIMUS:AS004:tower-receipt:v1','observation',revtag[:48],tick+1,rev,cp,fp,'',text)
    call('certified-tower-sense',epoch,'observation',revtag[:48],tick+1,'',put('text',text),put('token',token))
    tick, rev, cp,fp=state()
    offers=json.dumps([dict(key='converse',text='I could converse with Rosa Brandl.',tendency='approach',regulatory=0)],separators=(',',':'))
    token=sign('MINIMUS:AS004:tower-situated:v1','observation',revtag,tick,rev,cp,fp,offers)
    proposal=call('certified-tower-situated',epoch,'observation',revtag,put('offers',offers),put('token',token))
    p=proposal['policy_id'];preview=call('certified-tower-expression-preview',epoch,p)
    details=row('expression:tower-intent:'+p)
    with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True) as d:
        audit=json.loads(d.execute('select state_pressure_json from policy_decisions where id=?',(p,)).fetchone()[0])
    assert audit['social_context']['memory_id']==repeat['memory_id'],audit.get('social_context')
    assert before_rosa==row(r) and before_henry==row(h)
    if quiet and before_rosa['intent']=='defer':
        assert preview=={'state':'withheld','reason':'already_acknowledged_testimony'},preview
        assert before_rosa==row(r) and before_henry==row(h)
        return dict(quiet=True,initial_fingerprint=initial,written=None,selected_repeat=repeat['event_id'],new_question=rosa['event_id'],
            question_status=row(r)['status'],question_intent=row(r)['intent'],other_speaker_unchanged=True)
    if quiet!=2: assert preview['state']=='prepared'
    supported=os.environ.get('FIX_QUESTION','Are you tired?') in ('Are you tired?','Are you worn out?')
    candidate='No, I am not tired.' if supported else 'I heard your question, but I cannot give you a reliable answer.'
    if quiet==2:
        assert preview=={'state':'withheld','reason':'already_acknowledged_testimony'} and before_rosa==row(r) and before_henry==row(h)
        return dict(quiet=True,previous_implementation=True,written=None,question_status=row(r)['status'])
    assert preview['content']==(candidate if quiet else 'Good day. I am glad to have another opportunity to talk.'),preview
    if quiet: assert details['reply_candidate']['event_id']==rosa['event_id']
    with (db.parent/'test-written.txt').open('xb') as f:
        f.write(preview['content'].encode());f.flush();__import__('os').fsync(f.fileno())
    assert hashlib.sha256((db.parent/'test-written.txt').read_bytes()).hexdigest()==preview['digest']
    msg='\n'.join(('MINIMUS:tower-written-sink:v1',epoch,p,preview['key'],preview['digest'],'local-written-transcript'))
    ack=put('token',hmac.new(src,msg.encode(),hashlib.sha256).hexdigest())
    first=call('certified-tower-expression-ack',epoch,p,ack); replay=call('certified-tower-expression-ack',epoch,p,ack)
    assert first['acknowledged'] and replay['replayed'] and first['memory_id']==replay['memory_id']
    assert row(h)==before_henry
    assert row(r)['status']==('responded' if quiet else 'unresolved')
    return dict(quiet=bool(quiet),initial_fingerprint=initial,written=preview['content'],selected_repeat=repeat['event_id'],
        new_question=rosa['event_id'],question_status=row(r)['status'],question_intent=row(r)['intent'],other_speaker_unchanged=True,replay_same=True,
        condition=details.get('reply_condition'))

if __name__=='__main__':
    print(json.dumps(exercise(sys.argv[1],Path(sys.argv[2]),sys.argv[3],sys.argv[4],int(sys.argv[5])),indent=2))
