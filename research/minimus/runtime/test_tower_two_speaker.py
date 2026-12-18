"""Controlled signed two-speaker native cartridge experiment.
Not authentic pinned-provider speech or natural action selection. No DB mutation
or substituted policy after initialization; real native acquisition and ACK.
"""
import hashlib,hmac,json,pathlib,shutil

def exercise(initial, out, epoch, call, table, key, *, henry_fatigue=False, reported=False, regulation=False, hunger=False, named=False, interrupted=False):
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
    rosa=social(1,'Rosa Brandl','Are you hungry?' if hunger else 'Are you tired?')
    henry=social(2,'Henry Frankenstein','Are you tired?' if henry_fatigue else 'Is the flask sealed?')
    for got,actor in ((rosa,'Rosa Brandl'),(henry,'Henry Frankenstein')):
        row=intent(got['event_id'])
        assert row['actor']==actor and row['memory_id']==got['memory_id'] and row['status']=='unresolved'
        assert row['intent'] in ('consider_reply','defer')
    interruption=social(3,'Rosa Brandl','Will the door stay open?') if interrupted else None
    before_henry=intent(henry['event_id'])
    before_rosa=intent(rosa['event_id'])
    before_interrupt=intent(interruption['event_id']) if interruption else None
    if interruption:
        assert before_rosa['status']=='superseded'
        assert before_interrupt['status']=='unresolved' and before_interrupt['intent']=='consider_reply'
    target='Henry Frankenstein' if henry_fatigue else 'Rosa Brandl'
    chosen,other=(henry,rosa) if henry_fatigue else (rosa,henry)
    before_chosen,before_other=(before_henry,before_rosa) if henry_fatigue else (before_rosa,before_henry)
    revision=hashlib.sha256(b'controlled-dialogue-observation').hexdigest()
    # The production regulator requires a recognized room at the start.
    cue='I hear Rosa Brandl say: I am getting tired.' if reported else 'I feel worn out.'
    if hunger:
        speaker='Henry Frankenstein' if regulation or named else 'a visitor'
        cue=f'I hear {speaker} say: I am painfully hungry.' if reported else 'I am painfully hungry.'
    body=f'I am in my laboratory. I see {target}. {cue}'
    if interrupted:
        body+=' I see Rosa Brandl here with me.'
    tick,rev,cp,fp=state()
    token=signed('MINIMUS:AS004:tower-receipt:v1',epoch,'observation',revision[:48],int(tick)+1,rev,cp,fp,'',body)
    call('certified-tower-sense',db,epoch,'observation',revision[:48],int(tick)+1,'',file('observation',body),file('obs-token',token))
    tick,rev,cp,fp=state()
    verb='speak' if named else 'converse'
    packet=json.dumps([dict(key='converse',text=f'I could {verb} with {target}.',tendency='approach',regulatory=0)],separators=(',',':'))
    if regulation:
        packet=json.dumps(([
            dict(key='eat',text='I could eat.',tendency='approach',regulatory=0),
            dict(key='cook',text='I could cook.',tendency='approach',regulatory=0),
        ] if hunger else [
            dict(key='rest',text='I could rest for a while.',tendency='avoid',regulatory=0),
            dict(key='sleep',text='I could sleep.',tendency='avoid',regulatory=0),
        ]) + [dict(key='read',text='I could read.',tendency='explore',regulatory=0),
        ],separators=(',',':'))
    token=signed('MINIMUS:AS004:tower-situated:v1',epoch,'observation',revision,tick,rev,cp,fp,packet)
    selected=call('certified-tower-situated',db,epoch,'observation',revision,file('offers',packet),file('offer-token',token))
    if regulation:
        rows=selected['appraisal']['offer_appraisals']
        scores={k:rows[k]['regulatory'] for k in (('eat','cook','read') if hunger else ('rest','sleep','read'))}
        print(json.dumps(dict(experiment='signed_hunger_regulation' if hunger else 'signed_fatigue_regulation',reported=reported,
              regulatory=scores,selected=selected['selected_action'],
              motor_authority=selected['motor_authority'])),flush=True)
        if hunger:
            assert scores==({'eat':-.16,'cook':-.16,'read':0.} if reported else
                            {'eat':.20,'cook':.10,'read':0.}),scores
        else:
            assert scores==({'rest':0.,'sleep':0.,'read':0.} if reported else
                            {'rest':.08,'sleep':.20,'read':0.}),scores
        assert not selected['motor_authority']
        assert intent(rosa['event_id'])==before_rosa and intent(henry['event_id'])==before_henry
        return
    assert selected['selected_action']=='converse'
    policy=selected['policy_id']
    preview=call('certified-tower-expression-preview',db,epoch,policy)
    assert preview['state']=='prepared'
    eligible=before_chosen['intent']=='consider_reply'
    if henry_fatigue:
        assert eligible, before_chosen
    if named:
        row=table(db,'SELECT value FROM meta WHERE key=?',('expression:tower-intent:'+policy,))[0][0]
        bound=json.loads(row).get('reply_candidate')
        print(json.dumps(dict(experiment='named_reply_target',offer=target,
              quoted='Henry Frankenstein' if hunger else None,interrupted=interrupted,
              bound=bound['actor'] if bound else None,preview=preview['content'])),flush=True)
        assert (bound['actor'] if bound else None)==('Henry Frankenstein' if henry_fatigue else None)
    if hunger:
        assert not eligible, before_chosen
        print(json.dumps(dict(experiment='hunger_fallback',reported=reported,preview=preview['content'])),flush=True)
        if not reported:
            assert preview['content']=='Good day. I am quite hungry at present.',preview
    if eligible:
        assert preview['content']==('I heard your question, but I cannot give you a reliable answer.' if reported else 'Yes, I am tired.'),preview
    else:
        assert preview['content']!='Yes, I am tired.',preview
        if reported:
            assert preview['content']=='Good day. What brings you to the tower today?',preview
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
    assert intent(other['event_id'])==before_other
    if interruption:
        assert intent(interruption['event_id'])==before_interrupt
    final_chosen=intent(chosen['event_id'])
    if eligible:
        assert final_chosen['status']=='responded' and final_chosen['reply_memory_id']==got['memory_id']
    else:
        assert final_chosen==before_chosen
    assert len(table(db,'SELECT id FROM memories WHERE source=?',('local-emission:'+preview['key'],)))==1
    print(json.dumps(dict(experiment='controlled_signed_two_speaker_native',rosa_intent=before_rosa['intent'],henry_intent=before_henry['intent'],target=target,reported=reported,actual_delivered=preview['content'],grounded_reply_qualified=eligible and not reported,other_visitor_preserved=True,interrupted=interrupted,cold_ack_replay=True,authentic_provider_speech=False,natural_selection=False)),flush=True)
