"""Controlled signed two-speaker native cartridge experiment.
Not authentic pinned-provider speech or natural action selection. No DB mutation
or substituted policy after initialization; real native acquisition and ACK.
"""
import hashlib,hmac,json,pathlib,shutil

def exercise(initial, out, epoch, call, table, key, arm, utterance, observation, answer):
    out.mkdir()
    db=out/'dialogue.sqlite3';shutil.copyfile(initial,db)
    def digest():return hashlib.sha256(db.read_bytes()).hexdigest()
    def signed(domain,*fields):
        return hmac.new(bytes.fromhex(key),'\n'.join((domain,'pretorius',*map(str,fields))).encode(),hashlib.sha256).hexdigest()
    def file(name,text):
        p=out/name;p.write_text(text,encoding='utf-8');return p
    def state():
        s=call('certified-quiet-inspect',db)
        return s['waking_tick'],s['state_revision'],s['checkpoint_sha256'],call('certified-fingerprint',db)['state_sha256']
    def social(seq,actor,body):
        tick,rev,cp,fp=state()
        tag='L'+str(seq)+'-'+hashlib.sha256(body.encode()).hexdigest()[:32]
        text='I heard '+actor+' say, “'+body+'”'
        vector=json.dumps([.2,0,.5,0,0,0,0,0,0,0,0,0],separators=(',',':'))
        token=signed('MINIMUS:AS004:tower-social:v1',epoch,'observation',tag,int(tick)+1,rev,cp,fp,'',actor,vector,text)
        args=('certified-tower-social',db,epoch,'observation',tag,int(tick)+1,'',file('text-'+str(seq),text),file('token-'+str(seq),token),actor,file('vector-'+str(seq),vector))
        result=call(*args)
        before=digest();call(*args,code=2);assert digest()==before
        return result
    def intent(event):
        rows=table(db,'SELECT value FROM meta WHERE key=?',('expression:event-intent:'+event,))
        assert len(rows)==1,('Missing signed Tower question intention',event)
        return json.loads(rows[0][0])
    rosa=social(14,'Rosa Brandl','Are you tired?')
    henry=social(15,'Henry Frankenstein',utterance)
    for got,actor in ((rosa,'Rosa Brandl'),(henry,'Henry Frankenstein')):
        row=intent(got['event_id'])
        assert row['actor']==actor and row['memory_id']==got['memory_id'] and row['status']=='unresolved'
        assert row['intent'] in ('consider_reply','defer')
    before_henry=intent(henry['event_id'])
    before_rosa=intent(rosa['event_id'])
    revision=hashlib.sha256(b'controlled-dialogue-observation').hexdigest()
    # The production regulator requires a recognized room at the start.
    body='I am in my laboratory. I see Henry Frankenstein here with me. '+observation
    tick,rev,cp,fp=state()
    token=signed('MINIMUS:AS004:tower-receipt:v1',epoch,'observation',revision[:48],int(tick)+1,rev,cp,fp,'',body)
    call('certified-tower-sense',db,epoch,'observation',revision[:48],int(tick)+1,'',file('observation',body),file('obs-token',token))
    tick,rev,cp,fp=state()
    packet=json.dumps([dict(key='converse',text='I could speak with Henry Frankenstein.',tendency='approach',regulatory=0)],separators=(',',':'))
    token=signed('MINIMUS:AS004:tower-situated:v1',epoch,'observation',revision,tick,rev,cp,fp,packet)
    selected=call('certified-tower-situated',db,epoch,'observation',revision,file('offers',packet),file('offer-token',token))
    assert selected['selected_action']=='converse'
    policy=selected['policy_id']
    preview=call('certified-tower-expression-preview',db,epoch,policy)
    assert preview['state']=='prepared'
    record=json.loads(table(db,'SELECT value FROM meta WHERE key=?',('expression:tower-intent:'+policy,))[0][0])
    assert record['activity_memory_id'] is None and record['operation'] is None
    eligible=before_henry['intent']=='consider_reply'
    audited=json.loads(table(db,'SELECT state_pressure_json FROM policy_decisions WHERE id=?',(policy,))[0][0])
    assert audited['social_context']['memory_id']==henry['memory_id'],audited
    expected=answer
    if eligible:assert preview['content']==expected,(arm,utterance,preview,expected)
    else:assert not preview['content'].startswith(('Yes,','No,')),preview
    assert intent(rosa['event_id'])==before_rosa and intent(henry['event_id'])==before_henry
    # Controlled durable sink, using actual emitted bytes and native ACK.
    content=preview['content'].encode('utf-8')
    assert hashlib.sha256(content).hexdigest()==preview['digest']
    sink=out/'transcript.txt'
    with sink.open('xb') as f:
        import os
        f.write(content);f.flush();os.fsync(f.fileno())
    msg='\n'.join(('MINIMUS:tower-written-sink:v1',epoch,policy,preview['key'],preview['digest'],'local-written-transcript'))
    ack_token=hmac.new(bytes.fromhex(key),msg.encode(),hashlib.sha256).hexdigest()
    before=digest();call('certified-tower-expression-ack',db,epoch,policy,file('forged-ack','0'*64),code=2);assert digest()==before
    args=('certified-tower-expression-ack',db,epoch,policy,file('ack',ack_token))
    got=call(*args);assert got['acknowledged'] and not got['replayed']
    before=digest();replay=call(*args);assert replay['replayed'] and replay['memory_id']==got['memory_id'] and digest()==before
    assert intent(rosa['event_id'])==before_rosa
    final_henry=intent(henry['event_id'])
    if eligible:
        assert final_henry['status']=='responded' and final_henry['reply_memory_id']==got['memory_id']
    else:
        assert final_henry==before_henry
    assert len(table(db,'SELECT id FROM memories WHERE source=?',('local-emission:'+preview['key'],)))==1
    print(json.dumps(dict(arm=arm,utterance=utterance,observation=body,question=before_henry,actual_delivered=preview['content'],reply_condition=record['reply_condition'],final=final_henry,rosa_preserved=True,cold_ack_replay=True,eligible=eligible,authentic_provider_speech=False,natural_selection=False)),flush=True)


if __name__=='__main__':
 import sys,os,subprocess
 import sqlite3
 def table(db,sql,args=()):
    with sqlite3.connect(db) as c:return c.execute(sql,args).fetchall()
 initial=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);out.mkdir()
 neg='I am not hungry.'
 fatigue='I am getting tired.'
 rested='I am not tired.'
 unknown='I heard your question, but I cannot give you a reliable answer.'
 yes='I am painfully hungry.'
 cases=[
 ('Are you hungry?',neg,unknown,'No, I am not hungry.'),
 ('Good morning. Do you need food?',neg,unknown,'No, I am not hungry.'),
 ('Are you tired? Are you hungry?',fatigue+' '+neg,unknown,'I am tired, but I am not hungry.'),
 ('Do you need food? Are you worn out?',fatigue+' '+neg,unknown,'I am not hungry, but I am tired.'),
 ('Are you tired? Are you hungry?',rested+' '+neg,unknown,'I am neither tired nor hungry.'),
 ('Are you hungry? Are you tired?',rested+' '+neg,unknown,'I am neither hungry nor tired.'),
 ('Are you hungry?','I see a lamp.',unknown,unknown),
 ('Are you hungry?',yes+' '+neg,unknown,unknown),
 ('Are you tired? Are you hungry?',fatigue+' '+rested+' '+neg,unknown,unknown),
 ('Are you tired? Are you hungry?',neg,unknown,unknown),
 ('Are you hungry?','I see a note reading “The visitor wrote this. I am not hungry. More words.”',unknown,unknown),
 ('Are you hungry?','I hear Rosa say: The visitor spoke. I am not hungry. Then she left.',unknown,unknown),
 ('Are you hungry?',yes,'Yes, I am hungry.','Yes, I am hungry.'),
 ('Are you tired?',rested,'No, I am not tired.','No, I am not tired.'),
 ('Are you tired? Are you hungry?',rested+' '+yes,'I am not tired, but I am hungry.','I am not tired, but I am hungry.'),
 ]
 for i,(utterance,observation,b,c) in enumerate(cases):
  for arm,exe,expected in [('baseline',pathlib.Path(sys.argv[3]),b),('candidate',pathlib.Path(sys.argv[4]),c)]:
   def call(*args,code=0):
    p=subprocess.run([str(exe),*map(str,args)],capture_output=True,env=dict(os.environ,PATH='/nonexistent'),timeout=60)
    assert p.returncode==code,(args,p.returncode,p.stderr.decode(errors='replace'))
    return json.loads(p.stdout) if not code else None
   exercise(initial,out/('case-'+str(i)+'-'+arm),'minimus-autonomous-life',call,table,'33'*32,arm,utterance,observation,expected)
