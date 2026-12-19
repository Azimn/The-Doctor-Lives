"""Scoped SQLite controls for actual C preparation query. No full-brain claim."""
import ast,json,pathlib,re,sqlite3,sys
source=pathlib.Path(sys.argv[1]).read_text()
start=source.index('/* PHASE141_REPLY_CANDIDATE_BEGIN */')
end=source.index('/* PHASE141_REPLY_CANDIDATE_END */',start)
block=source[start:end]
query=''.join(ast.literal_eval(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"',block.split(',-1,&q,NULL)')[0]))
J=lambda x:json.dumps(x,separators=(',',':'))
def fixture():
    db=sqlite3.connect(':memory:')
    db.executescript('''CREATE TABLE policy_decisions(id TEXT PRIMARY KEY,tick,trigger,selected_action,state_pressure_json,selected_record_ids_json);
    CREATE TABLE memories(id TEXT PRIMARY KEY,source_event_id,source,created_tick,kind,active,external,evidence_class,text,tags_json);
    CREATE TABLE events(id TEXT PRIMARY KEY,source,tick,kind,external,evidence_class,payload_json);
    CREATE TABLE meta(key TEXT PRIMARY KEY,value);CREATE TABLE thoughts(id TEXT PRIMARY KEY,tick,trigger,generated_by);
    CREATE TEMP TABLE rt10_memory_owned(id TEXT PRIMARY KEY);''')
    for actor,eid in [('Rosa Brandl','r'),('Henry Frankenstein','h')]:
        mid='m'+eid; src='virtual-world:small-tower:epoch:observation:'+eid; text='Is the flask sealed?'; digest=eid*64
        db.execute('INSERT INTO memories VALUES(?,?,?,?,?,?,?,?,?,?)',(mid,eid,src,4,'social',1,0,'lived_runtime_memory',text,'[]'))
        db.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?)',(eid,src,4,'social',0,'lived_runtime_memory',J(dict(actor=actor,text=text))))
        db.execute('INSERT INTO rt10_memory_owned VALUES(?)',(mid,))
        db.execute('INSERT INTO thoughts VALUES(?,?,?,?)',('t'+eid,4,'event','neural_policy:d'+eid))
        db.execute('INSERT INTO policy_decisions VALUES(?,?,?,?,?,?)',('d'+eid,4,'event','approach','{}','[]'))
        intent=dict(actor=actor,event_id=eid,memory_id=mid,source=src,tick=4,status='unresolved',intent='consider_reply',thought_id='t'+eid,policy_id='d'+eid,content_sha256=digest,question_spans=[dict(flags=1)])
        heard=dict(actor=actor,event_id=eid,memory_id=mid,source=src,tick=4,status='segmented',authority='lexical_only',content_sha256=digest)
        db.execute('INSERT INTO meta VALUES(?,?)',('expression:event-intent:'+eid,J(intent)))
        db.execute('INSERT INTO meta VALUES(?,?)',('expression:heard-moves:'+mid,J(heard)))
    db.execute('INSERT INTO policy_decisions VALUES(?,?,?,?,?,?)',('p',5,'native_situated_source_choice','converse',J(dict(social_context=dict(memory_id='mh'),reply_context=dict(memory_id='mr'),offer_appraisals=dict(converse=dict(text='I could converse with Rosa Brandl.')))),J(['mr'])))
    db.execute('INSERT INTO meta VALUES(?,?)',('expression:tower-intent:p',J(dict(status='prepared'))))
    return db
cases=[('eligible Rosa',None,'r'),('Henry selected',"UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'$.reply_context.memory_id','mh','$.offer_appraisals.converse.text','I could converse with Henry Frankenstein.'),selected_record_ids_json='[\"mh\"]' WHERE id='p'",'h'),('deferred',"UPDATE meta SET value=json_set(value,'$.intent','defer') WHERE key='expression:event-intent:r'",None),('superseded',"UPDATE meta SET value=json_set(value,'$.status','superseded') WHERE key='expression:event-intent:r'",None),('unowned',"DELETE FROM rt10_memory_owned WHERE id='mr'",None),('protected',"UPDATE memories SET tags_json='[\"protected\"]' WHERE id='mr'",None),('quoted only',"UPDATE meta SET value=json_set(value,'$.question_spans',json('[{\"flags\":2}]')) WHERE key='expression:event-intent:r'",None),('no social context',"UPDATE policy_decisions SET state_pressure_json='{}' WHERE id='p'",None),('non-conversation',"UPDATE policy_decisions SET selected_action='read' WHERE id='p'",None),('mismatched actor',"UPDATE events SET payload_json=json_set(payload_json,'$.actor','Henry Frankenstein') WHERE id='r'",None),('digest mismatch',"UPDATE meta SET value=json_set(value,'$.content_sha256','bad') WHERE key='expression:heard-moves:mr'",None),('policy defer',"UPDATE policy_decisions SET selected_action='avoid' WHERE id='dr'",None)]
cases += [
    ('shared scene points to rival',None,'r'),
    ('selected history excludes speaker',"UPDATE policy_decisions SET selected_record_ids_json='[\"mh\"]' WHERE id='p'",None),
    ('different winning addressee',"UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'$.offer_appraisals.converse.text','I could converse with Henry Frankenstein.') WHERE id='p'",None),
    ('generic offer has no addressee',"UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'$.offer_appraisals.converse.text','I could converse.') WHERE id='p'",None),
    ('interruption superseded intent',"UPDATE meta SET value=json_set(value,'$.status','superseded') WHERE key='expression:event-intent:r'",None),
]
passed=0
for name,setup,expected in cases:
    db=fixture()
    if setup: db.execute(setup)
    before=db.execute("SELECT key,value FROM meta WHERE key LIKE 'expression:event-intent:%' ORDER BY key").fetchall()
    db.execute(query,('p',5))
    got=json.loads(db.execute("SELECT value FROM meta WHERE key='expression:tower-intent:p'").fetchone()[0]).get('reply_candidate')
    # Decode historical SQLite versions that stored the subquery as text.
    if isinstance(got,str) and sys.argv[1].endswith('baseline.h'): got=json.loads(got)
    ok=(got and got['event_id'])==expected
    passed+=ok
    assert db.execute("SELECT key,value FROM meta WHERE key LIKE 'expression:event-intent:%' ORDER BY key").fetchall()==before
    print(name+(': PASS' if ok else ': FAIL '+repr(got)))
print(f'{passed}/{len(cases)} scoped SQLite controls passed')
if not sys.argv[1].endswith('baseline.h'):
    scope=source.split('static int co_situated_social_recall(',1)[1].split(',-1,&q,NULL)',1)[0]
    recall=''.join(ast.literal_eval(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"',scope.split('if(sqlite3_prepare_v2(db,',1)[1]))
    db=fixture()
    prefix='virtual-world:small-tower:epoch:observation:'
    scene='I see Rosa Brandl and Henry Frankenstein.'
    db.execute("UPDATE memories SET created_tick=4 WHERE id='mh'")
    db.execute("UPDATE memories SET created_tick=3 WHERE id='mr'")
    db.execute("UPDATE events SET tick=3 WHERE id='r'")
    def selected(observation,offer):
        return [row[0] for row in db.execute(recall,(prefix,5,observation,offer))]
    assert selected(scene,None)==['mh','mr']
    assert selected(scene,'I could converse with Rosa Brandl.')==['mr']
    assert selected(scene,'I could converse with Henry Frankenstein.')==['mh']
    assert selected('I see Henry Frankenstein.','I could converse with Rosa Brandl.')==[]
    assert selected(scene,'I could converse.')==[]
    # An interruption by the same participant is now the newest encounter.
    db.execute("INSERT INTO memories SELECT 'mnew','new',source||'new',4,kind,active,external,evidence_class,'Never mind.','[]' FROM memories WHERE id='mr'")
    db.execute("INSERT INTO events SELECT 'new',source||'new',4,kind,external,evidence_class,json_set(payload_json,'$.text','Never mind.') FROM events WHERE id='r'")
    db.execute("INSERT INTO rt10_memory_owned VALUES('mnew')")
    assert selected(scene,'I could converse with Rosa Brandl.')==['mnew','mr']
    print('6/6 selected encounter query controls passed')
raise SystemExit(passed!=len(cases))
