import json,pathlib,hashlib
p=pathlib.Path(__file__).parent
rows=[json.loads(l) for l in (p/'native.jsonl').read_text().splitlines()]
assert len(rows)==30 and all(r['eligible'] and r['rosa_preserved'] and r['cold_ack_replay'] for r in rows)
assert [r['reply_condition'] for r in rows[1:12:2]]==[10,10,11,12,13,14]
for b,c in zip(rows[::2],rows[1::2]):
 assert b['utterance']==c['utterance'] and b['observation']==c['observation']
assert sum(b['actual_delivered']!=c['actual_delivered'] for b,c in zip(rows[::2],rows[1::2]))==6
for name,version in [('negative-controls346.log','3.46.1'),('negative-controls355.log','3.55.0')]:
 lines=(p/name).read_text().splitlines();assert len(lines)==116 and all(l.startswith(version+',') for l in lines)
r=json.loads((p/'compat.json').read_text());assert len(r)==4 and sum(x['returncode']==2 for x in r)==1 and all(x['byte_identical'] for x in r)
assert json.loads((p/'provider-coverage.json').read_text())['explicit_negative_hunger']==0
print('Verified 30 actual native replies, 232 component calls, 4 replay controls and coverage receipt.')
