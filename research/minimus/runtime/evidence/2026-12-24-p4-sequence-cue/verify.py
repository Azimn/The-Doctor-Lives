import collections, hashlib, json, sqlite3, statistics, sys
from pathlib import Path

def verify(rows, database):
    db=sqlite3.connect('file:'+str(Path(database).resolve())+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    records=list(db.execute("SELECT m.*,e.kind ek,e.source es,e.tick et,e.external ee,e.evidence_class ec,e.payload_json ep FROM memories m JOIN events e ON e.id=m.source_event_id WHERE m.kind='virtual_world_observation' AND m.active=1 AND m.source LIKE 'virtual-world:small-tower:%'"))
    src={}
    for r in records:
        if r['external']==r['ee']==0 and r['evidence_class']==r['ec']=='lived_runtime_memory' and r['kind']==r['ek'] and r['source']==r['es'] and r['created_tick']==r['et'] and json.loads(r['ep']).get('text')==r['text']:
            src[r['id']]=dict(r)
    def family(r): return r['source'].split(':action:')[0].split(':observation:')[0]
    actions=[r for r in src.values() if ':action:' in r['source']]
    def predecessor(r,role):
        return max((p for p in src.values() if family(p)==family(r) and p['created_tick']<r['created_tick'] and ':'+role+':' in p['source']),key=lambda p:(p['created_tick'],p['id']),default=None)
    episodes=[]
    for r in actions:
        obs=predecessor(r,'observation')
        if obs: episodes.append((r,obs,predecessor(obs,'action')))
    roots={r[0] for r in db.execute("SELECT DISTINCT json_extract(state_pressure_json,'$.mnemosyne_p4.memory_id') FROM policy_decisions WHERE json_type(state_pressure_json,'$.mnemosyne_p4.episode_time')='object'")}
    expected={r['id']:(r,o,a) for r,o,a in episodes if a and r['id'] in roots}
    assert len(expected)==6
    groups=collections.defaultdict(dict)
    for x in rows:
        assert x['root'] in expected and x['arm'] not in groups[x['root']]
        r,o,a=expected[x['root']]
        assert x['root_tick']==r['created_tick'] and x['body']==r['text'] and x['observation_id']==o['id'] and x['preceding_action_id']==a['id']
        peers=[(p,q,z) for p,q,z in episodes if family(p)==family(r) and p['text']==r['text']]
        observed=[(p,q,z) for p,q,z in peers if q['text']==o['text']]
        joint=[(p,q,z) for p,q,z in observed if z and z['text']==a['text']]
        assert [x['same_action_peers'],x['observation_peers'],x['sequence_peers']]==[len(peers),len(observed),len(joint)]
        cues={'observation':o['text'],'preceding_action':a['text'],'sequence':a['text']+' '+o['text']}
        assert x['query']==cues[x['arm']]
        assert len({v['id'] for v in x['pool']})==len(x['pool'])
        assert sorted(v['rank'] for v in x['pool'] if v['rank']<=48)==list(range(1,49))
        target=next(v for v in x['pool'] if v['id']==r['id'])
        assert target['text']==r['text']
        groups[x['root']][x['arm']]={'rank':target['rank'],'context':target['context'],'hits':target['hits'],'body_repeated_in_preceding_action':a['text']==r['text'],'same_action_peers':len(peers),'observation_peers':len(observed),'sequence_peers':len(joint),'top48_same_text':sum(v['rank']<=48 and v['text']==r['text'] for v in x['pool']),'tick':r['created_tick']}
    assert set(groups)==set(expected) and len(rows)==18
    for g in groups.values(): assert set(g)=={'observation','preceding_action','sequence'}
    stats={}
    for arm in ('observation','preceding_action','sequence'):
        s=[g[arm] for g in groups.values()]
        stats[arm]={'top48':sum(v['rank']<=48 for v in s),'median_rank':statistics.median(v['rank'] for v in s),'positive_context':sum(v['context']>0 for v in s)}
    obs=[g['observation'] for g in groups.values()]
    return {'arms':stats,'unique_observation':sum(v['observation_peers']==1 for v in obs),'unique_sequence':sum(v['sequence_peers']==1 for v in obs),'strict_peer_reduction':sum(v['sequence_peers']<v['observation_peers'] for v in obs),'roots':groups}

if __name__=='__main__':
    rows=[json.loads(s) for s in open(sys.argv[1])]
    result=verify(rows,sys.argv[2])
    print(json.dumps(result,indent=2))
