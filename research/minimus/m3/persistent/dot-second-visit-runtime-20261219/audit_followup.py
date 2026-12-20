import json, pathlib, sqlite3, sys
root=pathlib.Path(sys.argv[1])
out={}
for tag in ('off','identity_only'):
    p=root/tag/'native.sqlite3'
    with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as db:
        ps=db.execute("select id, state_pressure_json from policy_decisions where trigger='native_situated_source_choice' and selected_action='converse' order by tick").fetchall()
        assert len(ps)==2
        pid,payload=ps[-1]
        selected=json.loads(payload)['social_context']
        heard=db.execute("select text, source_event_id from memories where id=?",(selected['memory_id'],)).fetchone()
        assert heard
        seen=db.execute("select value from meta where key=?",("expression:heard-moves:"+selected["memory_id"],)).fetchone()
        (line,state)=db.execute("select content,state from emissions where delivery_key=?",("tower-conversation:"+pid,)).fetchone()
        assert state=='acknowledged'
        out[tag]={"selected_attributed_text":heard[0],"selected_text_has_lexical_record":bool(seen),
                  "selected_text_treated_as_verified_truth":selected['statement_truth_verified'],
                  "written":line}
print(json.dumps(out,indent=2))
