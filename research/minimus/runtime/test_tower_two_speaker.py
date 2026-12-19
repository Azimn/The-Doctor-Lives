"""Controlled signed two-speaker native cartridge experiment.
Not authentic pinned-provider speech or natural action selection. No DB mutation
or substituted policy after initialization; real native acquisition and ACK.
"""
import hashlib,hmac,json,pathlib,shutil

def exercise(initial, out, epoch, call, table, key, scenario=None):
    if scenario is None:
        # Keep the original artifact path and run independent cold forks.
        exercise(initial,out,epoch,call,table,key,'rosa')
        for variant in ('henry','interrupted','compete','loses'):
            exercise(initial,out.with_name(out.name+'-'+variant),epoch,call,table,key,variant)
        return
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
        text='I hear '+actor+' say: '+body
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
    rosa=social(1,'Rosa Brandl','Are you tired?')
    henry=social(2,'Henry Frankenstein','Is the flask sealed?')
    for got,actor in ((rosa,'Rosa Brandl'),(henry,'Henry Frankenstein')):
        row=intent(got['event_id'])
        assert row['actor']==actor and row['memory_id']==got['memory_id'] and row['status']=='unresolved'
        assert row['intent'] in ('consider_reply','defer')
    before_henry=intent(henry['event_id'])
    before_rosa=intent(rosa['event_id'])
    target='Rosa Brandl' if scenario=='rosa' else 'Henry Frankenstein'
    target_event=rosa if scenario=='rosa' else henry
    other_event=henry if scenario=='rosa' else rosa
    latest=target_event
    if scenario=='interrupted':
        latest=social(3,target,'Never mind.')
    before_target=intent(target_event['event_id'])
    before_other=intent(other_event['event_id'])
    revision=hashlib.sha256(b'controlled-dialogue-observation').hexdigest()
    # The production regulator requires a recognized room at the start.
    body='I am in my laboratory. I see Rosa Brandl and Henry Frankenstein. I feel worn out.'
    tick,rev,cp,fp=state()
    token=signed('MINIMUS:AS004:tower-receipt:v1',epoch,'observation',revision[:48],int(tick)+1,rev,cp,fp,'',body)
    call('certified-tower-sense',db,epoch,'observation',revision[:48],int(tick)+1,'',file('observation',body),file('obs-token',token))
    tick,rev,cp,fp=state()
    offers=[dict(key='converse',text='I could converse with '+target+'.',tendency='approach',regulatory=0)]
    if scenario in ('compete','loses'):
        offers.append(dict(key='rest' if scenario=='loses' else 'read',text='I could sit and rest.' if scenario=='loses' else 'I could consult my historical folios.',tendency='avoid' if scenario=='loses' else 'explore',regulatory=0))
    packet=json.dumps(offers,separators=(',',':'))
    token=signed('MINIMUS:AS004:tower-situated:v1',epoch,'observation',revision,tick,rev,cp,fp,packet)
    selected=call('certified-tower-situated',db,epoch,'observation',revision,file('offers',packet),file('offer-token',token))
    policy=selected['policy_id']
    audit, selected_ids=table(db,'SELECT state_pressure_json,selected_record_ids_json FROM policy_decisions WHERE id=?',(policy,))[0]
    audit=json.loads(audit)
    if scenario=='loses':
        assert selected['selected_action']=='rest',selected
        assert 'reply_context' not in audit,audit
        assert not table(db,'SELECT value FROM meta WHERE key=?',('expression:tower-intent:'+policy,))
        assert intent(rosa['event_id'])==before_rosa and intent(henry['event_id'])==before_henry
        print(json.dumps(dict(experiment=scenario,winner=selected['selected_action'],action_scores=selected['action_scores'],both_questions_preserved=True)),flush=True)
        return
    assert selected['selected_action']=='converse',selected
    assert audit['social_context']['memory_id']==(latest if scenario=='interrupted' else henry)['memory_id'],audit
    assert audit['reply_context']['memory_id']==latest['memory_id'],audit
    assert latest['memory_id'] in json.loads(selected_ids)
    preview=call('certified-tower-expression-preview',db,epoch,policy)
    assert preview['state']=='prepared'
    eligible=before_target['intent']=='consider_reply' and scenario!='interrupted'
    expected='Yes, I am tired.' if scenario=='rosa' else 'I heard your question, but I cannot give you a reliable answer.'
    if eligible:
        assert preview['content']==expected,preview
    else:
        assert preview['content']!=expected,preview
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
    assert intent(other_event['event_id'])==before_other
    final_target=intent(target_event['event_id'])
    if eligible:
        assert final_target['status']=='responded' and final_target['reply_memory_id']==got['memory_id']
    else:
        assert final_target==before_target
    assert len(table(db,'SELECT id FROM memories WHERE source=?',('local-emission:'+preview['key'],)))==1
    print(json.dumps(dict(experiment=scenario,target=target,rosa_intent=before_rosa['intent'],henry_intent=before_henry['intent'],winner=selected['selected_action'],action_scores=selected['action_scores'],actual_delivered=preview['content'],reply_qualified=eligible,other_preserved=True,cold_ack_replay=True,authentic_provider_speech=False,natural_selection=False)),flush=True)
