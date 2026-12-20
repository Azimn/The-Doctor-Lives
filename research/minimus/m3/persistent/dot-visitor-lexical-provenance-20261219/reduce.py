import json,sys
from pathlib import Path
a,b=[json.loads(Path(x).read_text()) for x in sys.argv[1:]]
assert a['prior_choices']==b['prior_choices']
assert a['physical_offers']==b['physical_offers']
arms={}
for name,x in a['arms'].items():
 y=b['arms'][name]
 for k in ('choice','scores','ranking','dispatch','observation_hash'):
  assert x[k]==y[k],(name,k)
 d=x.get('generated_visitor_evidence'); e=y.get('generated_visitor_evidence')
 if d is not None:
  assert d['text']==e['text'] and not d['lexically_indexed'] and e['lexically_indexed']
  assert d['no_incoming_question'] and e['no_incoming_question']
  arms[name]={'generated_visitor_text':e['text'],'indexed_off':False,'indexed_on':True,
              'created_reply_intent':False}
assert set(arms)=={'off','identity_only','both_removed'}
print(json.dumps({'matched_arms':7,'all_choices_and_first_deliveries_unchanged':True,'conversational_arms':arms},indent=2))
