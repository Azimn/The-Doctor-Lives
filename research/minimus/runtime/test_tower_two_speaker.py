"""Controlled signed two-speaker native qualification for issue #141.

The original founder and native recurrence are real; testimony, scene and sole
feasible offer are controlled inputs, not original-provider or natural-choice
claims. No persistent database editing or policy substitution after enrollment.
"""
import hashlib
import hmac
import json
import os
import shutil


def exercise(initial, out, epoch, call, table, key, fault_exe):
    out.mkdir()
    rosa_name = 'Rosa Brandl'
    henry_name = 'Henry Frankenstein'
    uncertainty = 'I heard your question, but I cannot give you a reliable answer.'
    fatigue = 'I feel worn out and find it hard to concentrate.'

    def signed(domain, *fields):
        return hmac.new(bytes.fromhex(key), '\n'.join((domain, 'pretorius', *map(str, fields))).encode(), hashlib.sha256).hexdigest()

    def digest(db):
        return hashlib.sha256(db.read_bytes()).hexdigest()

    def file(directory, name, text):
        p = directory / name
        p.write_text(text, encoding='utf-8')
        return p

    def state(db):
        s = call('certified-quiet-inspect', db)
        return s['waking_tick'], s['state_revision'], s['checkpoint_sha256'], call('certified-fingerprint', db)['state_sha256']

    def social(db, directory, seq, actor, body):
        tick, rev, cp, fp = state(db)
        tag = 'L' + str(seq) + '-' + hashlib.sha256(body.encode()).hexdigest()[:32]
        text = 'I hear ' + actor + ' say: ' + body
        vector = json.dumps([.2, 0, .5, 0, 0, 0, 0, 0, 0, 0, 0, 0], separators=(',', ':'))
        token = signed('MINIMUS:AS004:tower-social:v1', epoch, 'observation', tag, int(tick)+1, rev, cp, fp, '', actor, vector, text)
        args = ('certified-tower-social', db, epoch, 'observation', tag, int(tick)+1, '',
                file(directory, 'text-'+str(seq), text), file(directory, 'token-'+str(seq), token),
                actor, file(directory, 'vector-'+str(seq), vector))
        result = call(*args)
        before = digest(db)
        call(*args, code=2)
        assert digest(db) == before
        return result

    def intent(db, event):
        rows = table(db, 'SELECT value FROM meta WHERE key=?', ('expression:event-intent:'+event,))
        assert len(rows) == 1, ('Missing signed Tower question intention', event)
        return json.loads(rows[0][0])

    def setup(label, deferred=False, condition=fatigue, visible=True):
        directory = out / label
        directory.mkdir()
        db = directory / 'prechoice.sqlite3'
        shutil.copyfile(initial, db)
        if deferred:
            rosa = social(db, directory, 1, rosa_name, 'Are you tired?')
            henry = social(db, directory, 2, henry_name, 'Is the flask sealed?')
        else:
            # This fixed order yields two real approach decisions on the
            # certified founder. A later Henry declaration is recalled but
            # must not displace either unresolved question.
            henry = social(db, directory, 1, henry_name, 'Is the flask sealed?')
            rosa = social(db, directory, 2, rosa_name, 'Are you tired?')
            social(db, directory, 3, henry_name, 'The flask is on the bench.')
        r, h = rosa['event_id'], henry['event_id']
        before_rosa, before_henry = intent(db, r), intent(db, h)
        assert before_rosa['actor'] == rosa_name and before_rosa['memory_id'] == rosa['memory_id']
        assert before_henry['actor'] == henry_name and before_henry['memory_id'] == henry['memory_id']
        assert before_rosa['status'] == before_henry['status'] == 'unresolved'
        assert before_rosa['intent'] == ('defer' if deferred else 'consider_reply'), before_rosa
        assert before_henry['intent'] == 'consider_reply', before_henry
        body = 'I am in my laboratory. I see Henry Frankenstein here with me.'
        if visible:
            body += ' I see Rosa Brandl here with me.'
        body += ' ' + condition
        revision = hashlib.sha256(label.encode()).hexdigest()
        tick, rev, cp, fp = state(db)
        token = signed('MINIMUS:AS004:tower-receipt:v1', epoch, 'observation', revision[:48], int(tick)+1, rev, cp, fp, '', body)
        call('certified-tower-sense', db, epoch, 'observation', revision[:48], int(tick)+1, '',
             file(directory, 'observation', body), file(directory, 'obs-token', token))
        tick, rev, cp, fp = state(db)
        packet = json.dumps([dict(key='converse', text='I could speak with Rosa Brandl.', tendency='approach', regulatory=0)], separators=(',', ':'))
        token = signed('MINIMUS:AS004:tower-situated:v1', epoch, 'observation', revision, tick, rev, cp, fp, packet)
        files = (file(directory, 'offers', packet), file(directory, 'offer-token', token))
        return directory, db, revision, files, (r, h), (before_rosa, before_henry)

    def run_arm(setup_result, name, expected, respond, exe=None, lesion=False):
        directory, prechoice, revision, files, (r, h), (before_rosa, before_henry) = setup_result
        arm = directory / name
        arm.mkdir()
        db = arm / 'dialogue.sqlite3'
        shutil.copyfile(prechoice, db)
        pre_sha = digest(db)
        selected = call('certified-tower-situated', db, epoch, 'observation', revision, *files, exe=exe, reply_lesion=lesion)
        assert selected['selected_action'] == 'converse'
        policy = selected['policy_id']
        preview = call('certified-tower-expression-preview', db, epoch, policy)
        assert preview['state'] == 'prepared'
        audit = json.loads(table(db, 'SELECT value FROM meta WHERE key=?', ('expression:tower-intent:'+policy,))[0][0])
        context = selected['appraisal'].get('social_context')
        recalled_actor = table(db, 'SELECT json_extract(e.payload_json,\'$.actor\') FROM memories m JOIN events e ON e.id=m.source_event_id WHERE m.id=?', (context['memory_id'],))[0][0]
        assert recalled_actor == henry_name, context
        assert preview['content'] == expected, (name, preview, audit)
        if respond:
            assert audit['reply_candidate']['event_id'] == r
            assert audit['reply_candidate']['memory_id'] == before_rosa['memory_id']
            assert selected['appraisal']['reply_context']['memory_id'] == before_rosa['memory_id']
        else:
            assert 'reply_candidate' not in audit and 'reply_context' not in selected['appraisal']
        assert intent(db, r) == before_rosa and intent(db, h) == before_henry
        content = preview['content'].encode('utf-8')
        assert hashlib.sha256(content).hexdigest() == preview['digest']
        sink = arm / 'transcript.txt'
        with sink.open('xb') as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        msg = '\n'.join(('MINIMUS:tower-written-sink:v1', epoch, policy, preview['key'], preview['digest'], 'local-written-transcript'))
        ack_token = hmac.new(bytes.fromhex(key), msg.encode(), hashlib.sha256).hexdigest()
        before = digest(db)
        call('certified-tower-expression-ack', db, epoch, policy, file(arm, 'forged-ack', '0'*64), code=2)
        assert digest(db) == before
        args = ('certified-tower-expression-ack', db, epoch, policy, file(arm, 'ack', ack_token))
        # Crash after the transactional changes but before commit. Reopen
        # the cartridge and require the exact prior sealed state.
        before_state = call('certified-fingerprint', db)
        call(*args, exe=fault_exe, fault='tower-expression-before-commit', code=91)
        assert call('certified-fingerprint', db) == before_state
        assert intent(db, r) == before_rosa and intent(db, h) == before_henry
        clocks = call('certified-quiet-inspect', db)
        got = call(*args)
        assert got['acknowledged'] and not got['replayed']
        after_clocks = call('certified-quiet-inspect', db)
        assert after_clocks['waking_tick'] == clocks['waking_tick'] + 1
        assert after_clocks['neural_tick'] == clocks['neural_tick'] + 1
        before = digest(db)
        replay = call(*args)
        assert replay['replayed'] and replay['memory_id'] == got['memory_id'] and digest(db) == before
        assert intent(db, h) == before_henry
        final_rosa = intent(db, r)
        if respond:
            assert final_rosa['status'] == 'responded' and final_rosa['reply_memory_id'] == got['memory_id']
            assert final_rosa['reply_delivery_key'] == preview['key']
        else:
            assert final_rosa == before_rosa
        rows = table(db, 'SELECT id,source_event_id FROM memories WHERE source=? AND kind=\'confirmed_written_utterance\' AND external=0', ('local-emission:'+preview['key'],))
        assert len(rows) == 1 and rows[0][0] == got['memory_id']
        if respond:
            assert final_rosa['reply_event_id'] == rows[0][1]
        entry = json.loads(table(db, 'SELECT value FROM meta WHERE key=?', ('ipseity:tower-history:acquisition:'+got['memory_id'],))[0][0])
        assert entry['content'][0]['organ'] == 'Expression' and entry['content'][0]['mode'] == 'self_perception'
        assert entry['memory_binding']['id'] == got['memory_id']
        result = dict(arm=name, prechoice_sha256=pre_sha, selected=selected['selected_action'],
                      scores=selected['action_scores'], actual_delivered=preview['content'],
                      reply_binding=respond, rosa_status=final_rosa['status'], henry_preserved=True,
                      recurrent_steps=1, self_hearing_count=len(rows), rollback=True, cold_ack_replay=True,
                      generic_recalled_actor=recalled_actor)
        print(json.dumps(result), flush=True)
        return result

    generic = 'Good day. I am rather tired at present.'
    positive = setup('eligible')
    intact = run_arm(positive, 'intact', 'Yes, I am tired.', True)
    sham = run_arm(positive, 'sham', 'Yes, I am tired.', True, exe=fault_exe)
    lesion = run_arm(positive, 'lesion', generic, False, exe=fault_exe, lesion=True)
    restored = run_arm(positive, 'restored', 'Yes, I am tired.', True, exe=fault_exe)
    def comparable(arm):
        return {k: v for k, v in arm.items() if k != 'arm'}
    assert comparable(intact) == comparable(sham) == comparable(restored)
    assert lesion['scores'] == intact['scores'] and lesion['prechoice_sha256'] == intact['prechoice_sha256']
    run_arm(setup('deferred', deferred=True), 'deferred', generic, False)
    run_arm(setup('unknown', condition='I feel well.'), 'unknown', uncertainty, True)
    run_arm(setup('absent-target', visible=False), 'absent-target', generic, False)
    print(json.dumps(dict(experiment='controlled_signed_two_speaker_native',
                          grounded_reply_qualified=True, arms=7, sham_restoration_equal=True,
                          lesion_preserves_selection=True, authentic_provider_speech=False,
                          natural_selection=False)), flush=True)
