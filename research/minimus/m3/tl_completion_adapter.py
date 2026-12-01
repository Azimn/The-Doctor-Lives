"""Trusted-host research adapter for the original prospective completion path."""
import json
from doctor_lives import tower_prospective as ref

def install(db,path):
    db.enable_load_extension(True)
    try:db.load_extension(str(path))
    finally:db.enable_load_extension(False)

def complete_native(store,db,policy_id,outcome):
    if outcome['status']!='kept':return
    row=db.execute('SELECT selected_action,state_pressure_json FROM policy_decisions WHERE id=?',(policy_id,)).fetchone()
    action=row['selected_action'];audit=json.loads(row['state_pressure_json']).get('prospective_goals')
    if not audit or action.startswith('move_'):return
    memory=db.execute('SELECT text FROM memories WHERE id=?',(outcome['source_memory_id'],)).fetchone()
    for rid in audit['links'].get(action,[]):
        saved=db.execute('SELECT value FROM meta WHERE key=?',('telos:tower-prospective:'+rid,)).fetchone()
        if saved is None:raise PermissionError('Missing prospective goal')
        goal=json.loads(saved['value'])
        if goal['target']!=action or goal['room']!=audit['room']:continue
        # The existing outer authenticated physical completion transaction owns
        # this call and must roll back on any exception. Never commit here.
        source=ref.PREFIX+goal['origin_policy_id'];receipt=json.dumps(dict(outcome,prospective_id=rid),sort_keys=True)
        db.execute('SELECT minimus_telos_close(?,?,?,?,?)',(rid,source,store.tick,memory['text'],receipt)).fetchone()
