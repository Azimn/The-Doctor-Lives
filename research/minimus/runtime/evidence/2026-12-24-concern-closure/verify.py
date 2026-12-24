import json,pathlib,collections
P=pathlib.Path('.')
def load(n):return json.loads((P/n).read_text())
def rows(n):return [json.loads(x) for x in (P/n).read_text().splitlines()]
for name,count,broken in [('synthetic-natural139',139,0),('synthetic-question-346',2,1),('synthetic-question-355',2,1)]:
 r=rows(name+'.jsonl')
 assert len(r)==count and all(x['eligible']==1 and x['source'] and x['origin'] and x['memory'] for x in r)
 assert sum(x['status']=='broken' for x in r)==broken
 assert len({x['policy'] for x in r})==count
control=load('controls.json')
assert len(control)==22 and sum(x['baseline']==1 and x['candidate']==0 for x in control)==16
assert sum(x['baseline']==x['candidate']==1 for x in control)==2
assert sum(x['baseline']==x['candidate']==0 for x in control)==4
logs=load('lifecycle-evidence.json')
assert len(logs['sleep-recovery']['concerns'])==1 and logs['sleep-recovery']['concerns'][0]['status']=='resolved'
assert [e['transition'] for e in logs['sleep-recovery']['concern_events']]==['opened','resolved']
for arm,log in [('sleep-adverse','adverse-sleep.log'),('baseline-adverse','baseline-adverse.log')]:
 assert 'native cartridge custody mismatch' in (P/log).read_text()
 assert [e['transition'] for e in logs[arm]['concern_events']]==['opened'] and logs[arm]['concerns'][0]['status']=='open'
 assert logs[arm]['concern_events'][0]['source']=='invalid-opening-source'
assert sum('PASS:' in x for x in (P/'regression.log').read_text().splitlines())==921
assert '10582 cases' in (P/'regression.log').read_text()
print('143 actual terminal receipts, 22 component controls, 2 outer custody refusals, valid native closure and 921 regressions verified')
