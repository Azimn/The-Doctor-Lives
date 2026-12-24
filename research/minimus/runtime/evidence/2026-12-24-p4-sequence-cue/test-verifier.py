import copy,json,sys
from verify import verify
rows=[json.loads(s) for s in open(sys.argv[1])]
verify(rows,sys.argv[2])
def reject(name,changed):
    try: verify(changed,sys.argv[2])
    except (AssertionError,StopIteration,KeyError):
        print('PASS reject',name)
    else: raise AssertionError(name)
reject('one omitted arm',rows[:-1])
reject('one duplicate arm',rows+[rows[0]])
for key,val in [('observation_id','wrong'),('sequence_peers',999),('query','wrong'),('preceding_action_id','wrong')]:
    x=copy.deepcopy(rows);x[0][key]=val;reject('altered '+key,x)
